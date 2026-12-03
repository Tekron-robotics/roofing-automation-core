from src.automation_engine import engine


def test_roof_measurement_returns_positive_area():
    result = engine.run({"task": "roof_measurement", "input": {"length": 40, "width": 30, "pitch": 6}})
    assert result["status"] == "success"
    assert result["result"]["base_area_sqft"] == 1200.0
    assert result["result"]["total_area_with_waste_sqft"] > 1200


def test_material_estimator_calculates_squares():
    result = engine.run({"task": "material_estimator", "input": {"total_area_sqft": 1000, "waste_factor": 0.1}})
    assert result["status"] == "success"
    assert result["result"]["roofing_squares"] == 11.0


def test_unknown_task_returns_error():
    result = engine.run({"task": "not_a_task", "input": {}})
    assert result["status"] == "error"


def test_invalid_measurement_returns_error_not_exception():
    result = engine.run({"task": "roof_measurement", "input": {"length": -1, "width": 20}})
    assert result["status"] == "error"


def test_damage_detection_flags_high_severity():
    result = engine.run({"task": "damage_detection", "input": {"missing_shingles": 20, "soft_spots": 5}})
    assert result["status"] == "success"
    assert result["result"]["severity_level"] == "High"
