import math

from hypotheses import (
    create_hypotheses,
    predict_observations
)
from information import calculate_information_gain


def main():

    hypotheses = create_hypotheses()

    beliefs = {
        "square": 0.95,
        "triangle": 0.05
    }

    error_rate = 0.05

    # Evaluate an informative location
    predictions = predict_observations(
        hypotheses, 1, 1
    )

    informative_gain = calculate_information_gain(
        beliefs, predictions, error_rate
    )

    print(f"Location (1, 1): {informative_gain:.4f} bits")

    # Evaluate an uninformative location
    predictions = predict_observations(
        hypotheses, 3, 3
    )

    uninformative_gain = calculate_information_gain(
        beliefs, predictions, error_rate
    )

    print(f"Location (3, 3): {uninformative_gain:.4f} bits")

    # Verify expected results
    assert math.isclose(
        informative_gain, 0.1665, abs_tol=0.0001
    )

    assert math.isclose(
        uninformative_gain, 0.0, abs_tol=0.0001
    )

    # Evaluate all locations
    print("\nInformation gain map:")

    for row in range(7):

        row_values = []

        for column in range(7):

            predictions = predict_observations(
                hypotheses, row, column
            )

            gain = calculate_information_gain(
                beliefs, predictions, error_rate
            )

            row_values.append(f"{gain:.4f}")

        print("  ".join(row_values))

    print("\nAll tests passed.")


if __name__ == "__main__":
    main()