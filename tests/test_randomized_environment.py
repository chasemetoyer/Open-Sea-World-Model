import math
import random

from randomized_environment import (
    create_world,
    sample_world,
    create_position_hypotheses,
    create_position_beliefs,
    calculate_shape_beliefs
)


def main():

    world = create_world("triangle", 2, 3)

    print("Example world:")

    for row in world:
        print(row)

    assert len(world) == 9

    assert all(len(row) == 9 for row in world)

    assert world[2][5] == 1
    assert world[2][3] == 0
    assert world[6][7] == 1

    hypotheses = create_position_hypotheses()

    print("\nNumber of hypotheses:", len(hypotheses))

    assert len(hypotheses) == 50

    beliefs = create_position_beliefs(
        hypotheses,
        preferred_shape="square",
        confidence=0.95
    )

    print(
        f"Total probability: "
        f"{sum(beliefs.values()):.4f}"
    )

    assert math.isclose(
        sum(beliefs.values()), 1.0
    )

    shape_beliefs = calculate_shape_beliefs(beliefs)

    print("\nInitial shape beliefs:")

    for shape in shape_beliefs:

        print(
            f"{shape}: "
            f"{shape_beliefs[shape]:.2%}"
        )

    assert math.isclose(shape_beliefs["square"], 0.95)
    assert math.isclose(shape_beliefs["triangle"], 0.05)

    rng = random.Random(42)

    print("\nRandomly generated environments:")

    for i in range(5):

        sampled_world, truth = sample_world(rng)

        assert sampled_world == hypotheses[truth]

        print(f"World {i + 1}: {truth}")

    print("\nAll tests passed.")


if __name__ == "__main__":
    main()