import statistics
from typing import Dict, List, Optional, Tuple

import streamlit as st


class PatientModel:
    """Stores and cleans in-memory patient data."""

    def __init__(self):
        self._raw_patients: Dict[int, Dict[str, float]] = {
            101: {"Glucose": 95.0, "BMI": 22.5, "Age": 28.0, "BloodPressure": 115.0},
            102: {"Glucose": 145.0, "BMI": 0.0, "Age": 54.0, "BloodPressure": 135.0},
            103: {"Glucose": 112.0, "BMI": 29.1, "Age": 42.0, "BloodPressure": 122.0},
            104: {"Glucose": 180.0, "BMI": 36.4, "Age": 61.0, "BloodPressure": 142.0},
        }
        self._clean_initial_data()

    def _clean_initial_data(self) -> None:
        valid_bmis = [
            patient["BMI"]
            for patient in self._raw_patients.values()
            if patient["BMI"] > 0
        ]
        median_bmi = statistics.median(valid_bmis) if valid_bmis else 25.0

        for metrics in self._raw_patients.values():
            if metrics["BMI"] <= 0:
                metrics["BMI"] = round(median_bmi, 1)

    def get_all_ids(self) -> List[int]:
        return sorted(self._raw_patients.keys())

    def get_patient(self, patient_id: int) -> Optional[Dict[str, float]]:
        patient = self._raw_patients.get(patient_id)
        return patient.copy() if patient else None

    def update_patient(
        self,
        patient_id: int,
        updated_metrics: Dict[str, float],
    ) -> bool:
        if patient_id in self._raw_patients:
            self._raw_patients[patient_id].update(updated_metrics)
            return True
        return False


class ClinicalRiskService:
    """Calculates metric scores and the final diabetes risk category."""

    THRESHOLDS = {
        "Glucose": (100.0, 125.0),
        "BMI": (25.0, 29.9),
        "Age": (35.0, 55.0),
        "BloodPressure": (120.0, 130.0),
    }

    def calculate_metric_score(self, metric_name: str, value: float) -> int:
        if metric_name not in self.THRESHOLDS:
            return 0

        low_max, medium_max = self.THRESHOLDS[metric_name]
        if value <= low_max:
            return 0
        if value <= medium_max:
            return 1
        return 2

    def evaluate_patient_risk(
        self,
        metrics: Dict[str, float],
    ) -> Tuple[int, str]:
        total_score = sum(
            self.calculate_metric_score(metric, value)
            for metric, value in metrics.items()
        )

        if total_score <= 2:
            category = "Low Risk"
        elif total_score <= 5:
            category = "Moderate Risk"
        else:
            category = "High Risk"

        return total_score, category


def run_streamlit_app() -> None:
    """Displays the browser-based graphical user interface."""

    st.set_page_config(
        page_title="Diabetes Risk Scoring",
        page_icon="🩺",
        layout="centered",
    )

    st.markdown(
        """
        <style>
            .block-container {max-width: 850px; padding-top: 2rem;}
            .app-header {
                padding: 24px;
                color: white;
                border-radius: 16px;
                background: linear-gradient(135deg, #0f172a, #2563eb);
                margin-bottom: 25px;
            }
            .app-header h1 {margin: 0; font-size: 2rem;}
            .app-header p {margin: 8px 0 0 0; color: #dbeafe;}
            .report-panel {
                padding: 24px;
                border: 1px solid #cbd5e1;
                border-radius: 16px;
                background-color: #f8fafc;
                margin-top: 10px;
            }
            .low-risk {color: #15803d; font-size: 1.6rem; font-weight: bold;}
            .moderate-risk {color: #d97706; font-size: 1.6rem; font-weight: bold;}
            .high-risk {color: #dc2626; font-size: 1.6rem; font-weight: bold;}
        </style>
        <div class="app-header">
            <h1>Diabetes Risk Scoring System</h1>
            <p>Patient clinical risk assessment dashboard</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "patient_model" not in st.session_state:
        st.session_state.patient_model = PatientModel()

    model = st.session_state.patient_model
    service = ClinicalRiskService()

    st.subheader("1. Select Patient")
    patient_id = st.selectbox(
        "Patient ID",
        options=model.get_all_ids(),
        format_func=lambda value: f"Patient {value}",
    )

    patient_metrics = model.get_patient(patient_id)
    if patient_metrics is None:
        st.error(f"Patient ID {patient_id} was not found.")
        return

    st.subheader("2. Review or Modify Clinical Metrics")
    st.caption("You can change any value before calculating the risk.")

    with st.form(key=f"assessment_form_{patient_id}"):
        left_column, right_column = st.columns(2)

        with left_column:
            glucose = st.number_input(
                "Glucose (mg/dL)",
                min_value=0.0,
                value=float(patient_metrics["Glucose"]),
                step=1.0,
            )
            age = st.number_input(
                "Age (years)",
                min_value=0.0,
                value=float(patient_metrics["Age"]),
                step=1.0,
            )

        with right_column:
            bmi = st.number_input(
                "BMI (kg/m²)",
                min_value=0.0,
                value=float(patient_metrics["BMI"]),
                step=0.1,
            )
            blood_pressure = st.number_input(
                "Blood Pressure (mmHg)",
                min_value=0.0,
                value=float(patient_metrics["BloodPressure"]),
                step=1.0,
            )

        calculate_clicked = st.form_submit_button(
            "Calculate Risk",
            type="primary",
            use_container_width=True,
        )

    if calculate_clicked:
        updated_metrics = {
            "Glucose": float(glucose),
            "BMI": float(bmi),
            "Age": float(age),
            "BloodPressure": float(blood_pressure),
        }

        if model.update_patient(patient_id, updated_metrics):
            score, category = service.evaluate_patient_risk(updated_metrics)
            st.session_state.diagnostic_report = {
                "patient_id": patient_id,
                "score": score,
                "category": category,
            }
        else:
            st.error("The patient record could not be updated.")

    report = st.session_state.get("diagnostic_report")
    if report and report["patient_id"] == patient_id:
        category_class = {
            "Low Risk": "low-risk",
            "Moderate Risk": "moderate-risk",
            "High Risk": "high-risk",
        }.get(report["category"], "")

        st.subheader("3. Diagnostic Risk Report")
        st.markdown(
            f"""
            <div class="report-panel">
                <p>Patient ID</p>
                <h3>{report["patient_id"]}</h3>
                <p>Cumulative Score</p>
                <h2>{report["score"]} points</h2>
                <p>Risk Category</p>
                <div class="{category_class}">{report["category"].upper()}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


run_streamlit_app()
