import io
from collections.abc import Iterable, Iterator

import zstandard

GAME_START = "[Event "


def read_text_lines(file_path: str, progress: dict) -> Iterator[str]:
    decompressor = zstandard.ZstdDecompressor()
    with open(file_path, "rb") as compressed_file:
        binary_stream = decompressor.stream_reader(compressed_file, read_across_frames=True)
        text_stream = io.TextIOWrapper(binary_stream, encoding="utf-8", errors="replace")
        try:
            yield from text_stream
        except zstandard.ZstdError as error:
            progress["stop_reason"] = f"the file breaks off here ({error})"


def split_game_texts(lines: Iterable[str]) -> Iterator[str]:
    game_lines = []
    for line in lines:
        if line.startswith(GAME_START) and game_lines:
            yield "".join(game_lines)
            game_lines = []
        game_lines.append(line)
    if game_lines:
        yield "".join(game_lines)


def read_game_texts(file_path: str, progress: dict) -> Iterator[str]:
    yield from split_game_texts(read_text_lines(file_path, progress))
