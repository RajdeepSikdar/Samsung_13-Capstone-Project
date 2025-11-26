import subprocess
import os

CREATE_NEW_CONSOLE = 0x00000010

scripts = ["nids_simulator.py","hids_simulator.py","correlation_engine.py","aman_injector.py"]

for s in scripts:
    subprocess.Popen(["python", s], creationflags=CREATE_NEW_CONSOLE)