from io import IOBase, UnsupportedOperation

from pytest import MonkeyPatch


def monkeypatch_std_streams() -> None:
    """
    Monkeypatch standard streams to capture output.
    This function replaces sys.stdout and sys.stderr with custom streams.
    """
    import sys
    monkeypatch = MonkeyPatch()

    def monkeypatch_fileno(strm: IOBase, value: int) -> None:
        """Monkeypatch the fileno method of a stream."""
        try:
            strm.fileno()
            return
        except UnsupportedOperation:
            monkeypatch.setattr(strm, 'fileno', lambda: value)
    monkeypatch_fileno(sys.stdout, 1)
    monkeypatch_fileno(sys.stderr, 2)
