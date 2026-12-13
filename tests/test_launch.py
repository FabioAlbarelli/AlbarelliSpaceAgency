import socket
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src import asa, launch
from src.collector import exclusive


class Startup(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        for obj, key, value in [(asa, "ROOT", folder), (launch, "STATE", folder/"server.json"),
                                (launch, "CLI", folder/"cli")]:
            mock = patch.object(obj, key, value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_port_conflict(self):
        dist = asa.ROOT/"frontend/dist"
        dist.mkdir(parents=True)
        (dist/"index.html").touch()
        with socket.socket() as other:
            other.bind((launch.HOST, 0))
            other.listen()
            with self.assertRaisesRegex(SystemExit, "indisponível"):
                launch.serve(other.getsockname()[1], False)
            self.assertGreaterEqual(other.fileno(), 0)

    def test_cli_exclusion(self):
        with exclusive("collector"), self.assertRaises(BlockingIOError):
            with exclusive("collector"):
                self.fail("Segundo coletor")

    def test_reuse(self):
        with patch.object(sys, "argv", ["launch", "--no-browser"]), patch.object(
                launch, "existing", return_value={"port": 8123}), patch.object(launch, "serve") as serve:
            launch.main()
            serve.assert_not_called()

    def test_stop_own_instance(self):
        with patch.object(launch, "existing", return_value={"port": 8123, "token": "local"}), patch.object(
                launch, "request", return_value=True) as request:
            launch.stop()
            request.assert_called_once_with(8123, "local")
