from kgme import ledger


def read_session_note(dirs: ledger.Dirs, run: str) -> dict:
    notes = [
        event
        for event in ledger.read(dirs, run_id=run)
        if event["job"] == "session" and event["kind"] == "note"
    ]
    if not notes:
        raise LookupError(f"no session note of run {run} in {dirs.ledger}")
    return max(notes, key=lambda event: event["id"])
