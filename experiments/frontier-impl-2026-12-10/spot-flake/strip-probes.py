"""Remove the lane's probe tests and the temporary delay hook from the worktree's sources."""
from pathlib import Path

src = Path(r"C:\strehl-scratch\impl\wt\spot-flake\crates\strehl-ui\src")


def edit(name, transform):
    path = src / name
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    new = transform(text)
    if crlf:
        new = new.replace("\n", "\r\n")
    path.write_bytes(new.encode("utf-8"))
    print(name, len(text), "->", len(new))


def app_tests(text):
    i = text.index("/// Lane spot-flake PROBE")
    j = text.index("/// Lane spot-tool, round 5, rule 56 demonstration")
    text = text[:i] + text[j:]
    hook = ("    // PROBE (not for commit): the failing instant, forced.\n"
            "    if let Some(ms) = std::env::var(\"PROBE_TEST_DELAY_MS\").ok().and_then(|v| v.parse().ok()) {\n"
            "        std::thread::sleep(Duration::from_millis(ms));\n"
            "    }\n")
    assert text.count(hook) == 1
    return text.replace(hook, "")


def queue_tests(text):
    i = text.index("\n/// Lane spot-flake PROBE")
    return text[:i].rstrip("\n") + "\n"


edit("app-activities-tests.rs", app_tests)
edit("activity-queue-tests.rs", queue_tests)
