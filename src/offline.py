"""JSON in / out. Isolated from kRPC and from the web application."""
import json
import sys
from .dynamics import World, Craft, Scenario
from .predictor import predict


def replay(config):
    return predict(World(**config["world"]),Craft(**config["craft"]),Scenario(**config["scenario"]))


if __name__ == "__main__":
    try:
        print(json.dumps(replay(json.load(sys.stdin)),allow_nan=False))
    except (ArithmeticError,ValueError,TypeError) as error:
        print(json.dumps(dict(error_message=str(error))))
