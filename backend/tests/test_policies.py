from app.policies.loader import load_policy, load_recipe, validate_policy_schema


def test_load_recipe():
    recipe = load_recipe()
    assert recipe["id"] == "fastapi_feature_v1"
    assert "planner" in recipe["nodes"]


def test_load_policy_validates_schema():
    policy = load_policy("architecture_policy_v1")
    assert validate_policy_schema(policy) == []
    assert policy["id"] == "architecture_policy_v1"
