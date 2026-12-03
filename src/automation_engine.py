"""Tekron Robotics roofing automation calculation engine.

Provides deterministic roof measurement, material estimation, damage scoring,
and proposal calculations. Results are estimates and must be reviewed by a
qualified roofing professional before being used in a customer quote.
"""
from typing import Any, Callable
import traceback


class RoofingAutomationEngine:
    def __init__(self) -> None:
        self.registry: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}

    def register(self, task_name: str, handler: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        if not task_name or not callable(handler):
            raise ValueError("A task name and callable handler are required.")
        self.registry[task_name] = handler

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            if not isinstance(payload, dict):
                return self._error("Payload must be an object.")
            task = payload.get("task")
            data = payload.get("input", {})
            if not isinstance(task, str) or not task.strip():
                return self._error("Missing 'task' in payload.")
            if not isinstance(data, dict):
                return self._error("'input' must be an object.")
            handler = self.registry.get(task)
            if handler is None:
                return self._error(f"Unknown task '{task}'.")
            return {"status": "success", "task": task, "result": handler(data)}
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            return self._error(str(exc))
        except Exception as exc:
            return {"status": "exception", "message": str(exc), "trace": traceback.format_exc()}

    @staticmethod
    def _error(message: str) -> dict[str, str]:
        return {"status": "error", "message": message}


def _number(data: dict[str, Any], key: str, default: float = 0.0) -> float:
    value = float(data.get(key, default))
    if value < 0:
        raise ValueError(f"'{key}' cannot be negative.")
    return value


def measure_roof(data: dict[str, Any]) -> dict[str, Any]:
    length = _number(data, "length")
    width = _number(data, "width")
    pitch = _number(data, "pitch")
    waste = _number(data, "waste_factor", 0.10)
    if length <= 0 or width <= 0:
        raise ValueError("'length' and 'width' must be greater than zero.")
    if waste > 2:
        raise ValueError("'waste_factor' must be between 0 and 2.")
    base = length * width
    pitched = base * (1 + (pitch / 12) ** 2) ** 0.5
    total = pitched * (1 + waste)
    return {
        "base_area_sqft": round(base, 2),
        "pitch_adjusted_area_sqft": round(pitched, 2),
        "total_area_with_waste_sqft": round(total, 2),
        "inputs_used": {"length": length, "width": width, "pitch": pitch, "waste_factor": waste},
    }


def estimate_materials(data: dict[str, Any]) -> dict[str, Any]:
    area = _number(data, "total_area_sqft")
    waste = _number(data, "waste_factor", 0.10)
    if area <= 0:
        raise ValueError("'total_area_sqft' must be greater than zero.")
    if waste > 2:
        raise ValueError("'waste_factor' must be between 0 and 2.")
    adjusted = area * (1 + waste)
    squares = adjusted / 100
    return {
        "adjusted_area_sqft": round(adjusted, 2),
        "roofing_squares": round(squares, 2),
        "shingle_bundles": round(squares * 3, 1),
        "underlayment_rolls": round(adjusted / 400, 1),
        "ridge_cap_bundles": round(squares * 1.1, 1),
        "nails_lbs": round(squares * 2.5, 1),
        "inputs_used": {"total_area_sqft": area, "waste_factor": waste},
    }


def detect_damage(data: dict[str, Any]) -> dict[str, Any]:
    missing = _number(data, "missing_shingles")
    cracked = _number(data, "cracked_shingles")
    granules = _number(data, "granule_loss_percent")
    soft = _number(data, "soft_spots")
    hail = _number(data, "hail_marks")
    age = _number(data, "age_years")
    score = missing * 2 + cracked * 1.5 + granules / 10 + soft * 4 + hail * 0.5 + age / 5
    if score < 10:
        severity, recommendation = "Low", "Minor repairs recommended."
    elif score < 25:
        severity, recommendation = "Moderate", "Repairs needed soon."
    else:
        severity, recommendation = "High", "Professional inspection and replacement estimate recommended."
    return {
        "severity_score": round(score, 2),
        "severity_level": severity,
        "recommendation": recommendation,
        "insurance_flag": score >= 20,
        "inputs_used": {
            "missing_shingles": missing, "cracked_shingles": cracked,
            "granule_loss_percent": granules, "soft_spots": soft,
            "hail_marks": hail, "age_years": age,
        },
    }


def generate_proposal(data: dict[str, Any]) -> dict[str, Any]:
    measurement = data.get("measurement") or {}
    materials = data.get("materials") or {}
    damage = data.get("damage") or {}
    pricing = data.get("pricing") or {}
    if not all(isinstance(x, dict) for x in (measurement, materials, damage, pricing)):
        raise ValueError("measurement, materials, damage, and pricing must be objects.")
    squares = float(materials.get("roofing_squares", 0))
    bundles = float(materials.get("shingle_bundles", 0))
    underlayment = float(materials.get("underlayment_rolls", 0))
    ridge = float(materials.get("ridge_cap_bundles", 0))
    nails = float(materials.get("nails_lbs", 0))
    labor = squares * float(pricing.get("labor_per_square", 0))
    shingles = bundles * float(pricing.get("shingle_bundle_cost", 0))
    underlayment_total = underlayment * float(pricing.get("underlayment_roll_cost", 0))
    ridge_total = ridge * float(pricing.get("ridge_cap_bundle_cost", 0))
    nails_total = nails * float(pricing.get("nail_cost_per_lb", 0))
    material_total = shingles + underlayment_total + ridge_total + nails_total
    return {
        "proposal_summary": {
            "total_area_sqft": measurement.get("total_area_with_waste_sqft"),
            "severity_level": damage.get("severity_level"),
            "recommendation": damage.get("recommendation"),
            "insurance_flag": damage.get("insurance_flag"),
        },
        "cost_breakdown": {
            "labor_total": round(labor, 2), "shingles_total": round(shingles, 2),
            "underlayment_total": round(underlayment_total, 2),
            "ridge_cap_total": round(ridge_total, 2), "nails_total": round(nails_total, 2),
            "material_total": round(material_total, 2),
            "grand_total": round(labor + material_total, 2),
        },
        "inputs_used": {"measurement": measurement, "materials": materials, "damage": damage, "pricing": pricing},
    }


engine = RoofingAutomationEngine()
engine.register("roof_measurement", measure_roof)
engine.register("material_estimator", estimate_materials)
engine.register("damage_detection", detect_damage)
engine.register("proposal_generator", generate_proposal)
