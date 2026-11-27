import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline


def predict_waiting_time(
    connection,
    department,
    doctor,
    people_ahead
):
    """
    Predict patient waiting time.

    Uses ML when enough historical data exists.
    Otherwise uses a data-based fallback.
    """

    cursor = connection.cursor()

    # --------------------------------------------------
    # Get historical waiting-time data
    # --------------------------------------------------

    cursor.execute(
        """
        SELECT
            department,
            doctor,
            people_ahead_at_join,
            created_at,
            actual_wait_minutes
        FROM patients
        WHERE actual_wait_minutes IS NOT NULL
        AND actual_wait_minutes >= 0
        AND actual_wait_minutes <= 180
        """
    )

    records = cursor.fetchall()

    # --------------------------------------------------
    # Calculate average consultation time
    # --------------------------------------------------

    cursor.execute(
        """
        SELECT AVG(consultation_minutes) AS avg_time
        FROM patients
        WHERE consultation_minutes IS NOT NULL
        AND consultation_minutes > 0
        AND consultation_minutes <= 30
        """
    )

    result = cursor.fetchone()

    if result and result["avg_time"]:
        average_time = float(result["avg_time"])
    else:
        average_time = 5.0

    # --------------------------------------------------
    # Find currently serving patient
    # --------------------------------------------------

    cursor.execute(
        """
        SELECT
            serving_started_at
        FROM patients
        WHERE doctor = %s
        AND status = 'Serving'
        ORDER BY serving_started_at ASC
        LIMIT 1
        """,
        (doctor,)
    )

    serving_patient = cursor.fetchone()

    remaining_time = 0.0

    if serving_patient and serving_patient["serving_started_at"]:

        cursor.execute(
            """
            SELECT
                TIMESTAMPDIFF(
                    SECOND,
                    %s,
                    NOW()
                ) / 60.0 AS elapsed_minutes
            """,
            (serving_patient["serving_started_at"],)
        )

        elapsed_result = cursor.fetchone()

        elapsed_minutes = float(
            elapsed_result["elapsed_minutes"]
        )

        # Don't allow remaining time to become negative
        remaining_time = max(
            average_time - elapsed_minutes,
            0
        )

    # --------------------------------------------------
    # FALLBACK
    # --------------------------------------------------

    if len(records) < 10:

        estimated_time = (
            remaining_time
            +
            (people_ahead * average_time)
        )

        cursor.close()

        return round(
            estimated_time,
            1
        ), "Fallback"

    # --------------------------------------------------
    # Convert historical records to DataFrame
    # --------------------------------------------------

    data = []

    for record in records:

        created_at = record["created_at"]

        data.append({
            "department": record["department"],
            "doctor": record["doctor"],
            "people_ahead": record["people_ahead_at_join"],
            "hour": created_at.hour,
            "day_of_week": created_at.weekday(),
            "actual_wait": float(
                record["actual_wait_minutes"]
            )
        })

    df = pd.DataFrame(data)

    # --------------------------------------------------
    # Features and target
    # --------------------------------------------------

    X = df[
        [
            "department",
            "doctor",
            "people_ahead",
            "hour",
            "day_of_week"
        ]
    ]

    y = df["actual_wait"]

    categorical_features = [
        "department",
        "doctor"
    ]

    numerical_features = [
        "people_ahead",
        "hour",
        "day_of_week"
    ]

    # --------------------------------------------------
    # Preprocessing
    # --------------------------------------------------

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore"
                ),
                categorical_features
            ),
            (
                "numerical",
                "passthrough",
                numerical_features
            )
        ]
    )

    # --------------------------------------------------
    # Random Forest
    # --------------------------------------------------

    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
        min_samples_leaf=2
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model)
        ]
    )

    pipeline.fit(X, y)

    # --------------------------------------------------
    # Predict
    # --------------------------------------------------

    # Predict the AI baseline with no people ahead.
# We add queue time separately so that more people ahead
# always increases the estimated waiting time logically.

    current_data = pd.DataFrame([{
        "department": department,
        "doctor": doctor,
        "people_ahead": 0,
        "hour": pd.Timestamp.now().hour,
        "day_of_week": pd.Timestamp.now().weekday()
    }])

    ai_baseline = pipeline.predict(current_data)[0]
    ai_baseline = max(0, float(ai_baseline))

    # Estimate additional time for each patient ahead
    queue_time = people_ahead * average_time

    # Final estimate:
    # current serving patient's remaining time
    # + AI baseline
    # + estimated time for patients ahead
    estimated_time = (
        remaining_time
        + ai_baseline
        + queue_time
    )

    cursor.close()

    return round(estimated_time, 1), "AI"