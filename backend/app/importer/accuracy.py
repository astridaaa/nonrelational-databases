import math

STARTING_CENTIPAWNS = 15
WIN_PERCENT_SLOPE = 0.00368208
ACCURACY_SCALE = 103.1668
ACCURACY_DECAY = 0.04354
ACCURACY_SHIFT = 3.1669
LOWEST_ACCURACY = 0
HIGHEST_ACCURACY = 100
ACCURACY_DECIMALS = 1


def compute_win_percent(centipawns: int) -> float:
    return 50 + 50 * (2 / (1 + math.exp(-WIN_PERCENT_SLOPE * centipawns)) - 1)


def compute_move_accuracy(win_before: float, win_after: float) -> float:
    accuracy = ACCURACY_SCALE * math.exp(-ACCURACY_DECAY * (win_before - win_after)) - ACCURACY_SHIFT
    return min(max(accuracy, LOWEST_ACCURACY), HIGHEST_ACCURACY)


def compute_average(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), ACCURACY_DECIMALS)


def compute_accuracy(evaluations: list[int]) -> dict | None:
    if not evaluations:
        return None
    white_accuracies = []
    black_accuracies = []
    white_win_before = compute_win_percent(STARTING_CENTIPAWNS)
    for ply, centipawns in enumerate(evaluations):
        white_win_after = compute_win_percent(centipawns)
        if ply % 2 == 0:
            white_accuracies.append(compute_move_accuracy(white_win_before, white_win_after))
        else:
            black_accuracies.append(compute_move_accuracy(100 - white_win_before, 100 - white_win_after))
        white_win_before = white_win_after
    return {"white": compute_average(white_accuracies), "black": compute_average(black_accuracies)}
