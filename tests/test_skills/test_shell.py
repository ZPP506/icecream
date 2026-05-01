import skills.shell.skill as m


def test_run_echo():
    result = m.run_shell.invoke({"command": "echo hello"})
    assert "hello" in result


def test_run_timeout():
    result = m.run_shell.invoke({"command": "sleep 60", "timeout": 1})
    assert "timed out" in result.lower() or "timeout" in result.lower()


def test_blocked_command():
    result = m.run_shell.invoke({"command": "sudo rm -rf /"})
    assert "blocked" in result.lower()
