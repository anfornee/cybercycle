"""Local Windows ride launcher. No automatic route toggle or uploads."""
from pathlib import Path
import ctypes
import datetime
import ipaddress
import os
import subprocess
import sys
import time
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

repo = Path(__file__).resolve().parents[1]
private = repo / "local-data"
scripts = repo / "experiments"
sys.path.insert(0, str(scripts))
mods = Path(r"C:\Program Files (x86)\GOG Galaxy\Games\Cyberpunk 2077\bin\x64\plugins\cyber_engine_tweaks\mods\CyberCyclePose").parent
pose = mods / "CyberCyclePose"
hud = mods / "CyberCycleHUD"
endpoint = os.environ.get("CYBERCYCLE_QZ", "")


def check():
	import garmin_fit_sdk
	import route_trial
	from importlib.util import find_spec
	if not find_spec("vgamepad"):
		raise RuntimeError("Install vgamepad for this Python interpreter.")
	for path in [pose / "init.lua", hud / "init.lua", scripts / "route_trial.py",
				scripts / "climb_hud.py", scripts / "ride_fit.py", scripts / "ride_history.py"]:
		if not path.is_file():
			raise FileNotFoundError(path)
	for name in ("route_trial.py", "climb_hud.py", "ride_fit.py", "ride_history.py"):
		compile((scripts / name).read_bytes(), name, "exec")
	return route_trial.load_route


def game_pid():
	command = """
	$ErrorActionPreference='Stop'
	$other=Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe' OR Name='py.exe'" |
		Where-Object {$_.CommandLine -match '(route_trial|climb_hud|ride_fit|ride_history|steering_pulse)[.]py'}
	if($other){'busy'}else{Get-Process Cyberpunk2077 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id}
	"""
	result = subprocess.check_output(["powershell.exe", "-NoProfile", "-Command", command],
									text=True, creationflags=subprocess.CREATE_NO_WINDOW).strip()
	if result == "busy":
		raise RuntimeError("An existing ride or history process is running. Stop it before launching.")
	if not result.isdigit():
		raise RuntimeError("Start Cyberpunk 2077 and load your save while parked, then open this shortcut.")
	return result


def commands(route, pid, url, log, helper_pid):
	prefix = [sys.executable, "-B", "-u"]
	helper = prefix + [Path(__file__).resolve(), "--helper", route, "--live", pid, "--mod", pose,
					"--qz", url, "--rejoin", "--enable-resistance"]
	observer = prefix + [scripts / "climb_hud.py", log, pose, hud / "ride.txt", url,
						str(helper_pid), route, "--enable-resistance"]
	recorder = prefix + [scripts / "ride_fit.py", "--pose", pose, "--hud", hud, "--route", route]
	return helper, observer, recorder


def session(route, pid, url, game_handle):
	stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
	log = private / ("ride-" + stamp + ".log")
	errors = log.with_suffix(".err")
	print("Route:", route.name, "| QZ:", url, "\nHelper log:", log)
	print("Check HUD watts, RPM and bike load. Keep AutoDrive off. Toggle the route yourself.")
	print("Wait for the FIT result before stopping. Park and toggle off before pressing Ctrl+C here.")
	os.environ["TUDO_URL"] = "https://tudo-delta.vercel.app"
	private.mkdir(exist_ok=True)
	children = []
	with log.open("xb") as output, errors.open("xb") as err:
		try:
			output.write(f"QZ: {url}\n".encode("ascii"))
			output.flush()
			helper = subprocess.Popen(commands(route, pid, url, log, 0)[0], stdout=output, stderr=err, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
			children.append(helper)
			_, observer, recorder = commands(route, pid, url, log, helper.pid)
			children.append(subprocess.Popen(observer))
			children.append(subprocess.Popen(recorder))
			while all(child.poll() is None for child in children):
				if ctypes.windll.kernel32.WaitForSingleObject(game_handle, 500) != 258:
					print("Game closed or unavailable. Shutting down ride scripts.")
					return
			print("A component exited. Check the bike load and helper errors:", errors)
		except KeyboardInterrupt:
			print("Stopping the ride session. Check physical load.")
		finally:
			if children and helper.poll() is None:
				import signal
				try:
					os.kill(helper.pid, signal.CTRL_BREAK_EVENT)
				except OSError:
					print('Check helper status and physical load.')
			for child in children:
				try:
					child.wait(timeout=4)
				except subprocess.TimeoutExpired:
					child.terminate()


def capture_only():
	import route_trial
	route_trial._write_route_list(pose, None)
	print("Capture only | Route library ready. Close this window to stop.")
	while True:
		if (pose / "ui-request.txt").exists() or (pose / "selector-request.txt").exists():
			route_trial.process_ui_request(pose, None, [], capture_only=True)
			print("Library request processed", flush=True)
		time.sleep(0.15)


def choose_mode(window):
	window.title("CyberCycle Ride")
	window.resizable(False, False)
	choice = None

	def select(mode):
		nonlocal choice
		choice = mode
		window.quit()

	window.protocol("WM_DELETE_WINDOW", lambda: select(None))
	window.bind("<Escape>", lambda event: select(None))
	panel = tk.Frame(window, padx=24, pady=18)
	panel.pack()
	tk.Label(panel, text="Choose a mode", font=("Segoe UI", 15, "bold")).pack(anchor="w")
	for mode, title, detail in (
		("capture", "Capture only", "Record and save routes without a bike connection."),
		("ride", "Full ride", "Choose a route and confirm QZ and ride controls."),
	):
		tk.Button(panel, text=title, command=lambda m=mode: select(m),
				font=("Segoe UI", 11), pady=5).pack(fill="x", pady=(14, 3))
		tk.Label(panel, text=detail).pack(anchor="w")
	tk.Button(panel, text="Cancel", command=lambda: select(None)).pack(anchor="e", pady=(16, 0))
	window.update_idletasks()
	x = (window.winfo_screenwidth() - window.winfo_reqwidth()) // 2
	y = (window.winfo_screenheight() - window.winfo_reqheight()) // 2
	window.geometry(f"+{x}+{y}")
	window.deiconify()
	window.mainloop()
	window.withdraw()
	return choice


def main():
	os.chdir(repo)
	if "--check" in sys.argv:
		check()
		route = private / "6th-street.json"
		for cmd in commands(route, "123", "dircon://" + endpoint, private / "test.log", 456):
			print(Path(cmd[3]).name, route in cmd)
		return
	window = tk.Tk()
	window.withdraw()
	window.attributes("-topmost", True)
	mode = "capture" if sys.argv[1:] == ["--capture-only"] else choose_mode(window)
	if mode is None:
		window.destroy()
		return
	mutex = ctypes.windll.kernel32.CreateMutexW
	mutex.restype = ctypes.c_void_p
	lock = mutex(None, False, "Local\\CyberCycleRideLauncher")
	if not lock or ctypes.windll.kernel32.GetLastError() == 183:
		messagebox.showinfo("CyberCycle Ride", "Another session is already running. "
							"Stop it before switching modes.", parent=window)
		window.destroy()
		return
	if mode == "capture":
		window.destroy()
		return capture_only()
	load = check()
	pid = game_pid()
	default = private / "6th-street.json"
	folder = private if default.is_file() else repo / "exports"
	selected = filedialog.askopenfilename(parent=window, title="CyberCycle | Choose your route",
		initialdir=folder, initialfile=default.name if default.is_file() else "",
		filetypes=[("Ride route", "*.json")])
	if not selected:
		return
	route = Path(selected)
	points = load(route)
	address = simpledialog.askstring("CyberCycle | QZ", "Confirm your phone's QZ DirCon IPv4 address and port",
									initialvalue=endpoint, parent=window)
	if not address:
		return
	host, port = address.strip().split(":")
	ip = ipaddress.IPv4Address(host)
	if not ip.is_private or ip.is_loopback or not 1 <= int(port) <= 65535:
		raise ValueError("Use your phone's local IP and port.")
	url = f"dircon://{ip}:{int(port)}"
	if not messagebox.askyesno("CyberCycle | Arm ride", f"{route.stem}   {(len(points)-1)/1000:.2f} km\n{url}\n\n"
			"Start FIT recording, HUD, power-driven speed and steering assistance, and arm bike resistance (levels 1-12)?\n\n"
			"Stay parked with AutoDrive off and the physical stop accessible. Use one controller. "
			"Check the HUD before toggling the route. Upload requires your choice after the ride.",
			default="no", parent=window):
		return
	window.destroy()
	if pid != game_pid():
		raise RuntimeError("Game changed. Relaunch while parked.")
	kernel = ctypes.windll.kernel32
	kernel.OpenProcess.restype = ctypes.c_void_p
	handle = kernel.OpenProcess(0x100000, False, int(pid))
	if not handle:
		raise RuntimeError("Cannot monitor game exit. Relaunch with the game running.")
	try:
		session(route, pid, url, ctypes.c_void_p(handle))
	finally:
		kernel.CloseHandle(ctypes.c_void_p(handle))


if __name__ == "__main__":
	if sys.argv[1:2] == ["--helper"]:
		import signal
		import runpy
		signal.signal(signal.SIGBREAK, signal.default_int_handler)
		sys.argv = [str(scripts / "route_trial.py")] + sys.argv[2:]
		runpy.run_path(sys.argv[0], run_name="__main__")
		sys.exit(0)
	try:
		main()
	except Exception as error:
		traceback.print_exc()
		if "--check" in sys.argv:
			raise
		input("Press Enter to close.")
