import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import publishing_state as state


class StateTest(unittest.TestCase):
    @patch.dict(os.environ, {"GITHUB_REPOSITORY":state.OWNER_REPO,"GITHUB_REF":"refs/heads/main",
                             "GIT_CONFIG_COUNT":"0","GIT_CONFIG_NOSYSTEM":"1",
                             "GIT_CONFIG_GLOBAL":os.devnull})
    def test_isolated_receipt(self):
        def git(*args):
            return subprocess.check_output(["git",*args],text=True).strip()
        with tempfile.TemporaryDirectory() as directory:
            old=Path.cwd()
            try:
                os.chdir(directory)
                git("init","-q","-b","main")
                git("config","user.name","test")
                git("config","user.email","test@example.invalid")
                for name in state.FILES:
                    Path(name).write_text("[]")
                Path("code.py").write_text("# main")
                git("add",".")
                git("commit","-qm","baseline")
                original=git("rev-parse","main")
                git("branch",state.BRANCH)
                git("clone","-q","--bare",".","remote.git")
                git("remote","add","origin",str(Path("remote.git").resolve()))
                state.load()
                Path("posted.json").write_text('[{"receipt":1}]')
                state.save()
                Path("posted.json").write_text("[]")
                state.load()
                self.assertEqual(Path("posted.json").read_text(),'[{"receipt":1}]')
                self.assertEqual(git("--git-dir=remote.git","rev-parse","main"),original)
                self.assertEqual(git("ls-tree","--name-only","FETCH_HEAD").splitlines(),list(state.FILES))
                with patch.dict(os.environ,{"GITHUB_REF":"refs/heads/feature"}):
                    with self.assertRaises(RuntimeError):
                        state.save()
            finally:
                os.chdir(old)
