"""Simulador en vivo del gato con exactamente cuatro servos.

Ejecutar: python remotion.py
Los botones cambian la intención que normalmente enviaría la IA al ESP32.
"""
import math
import os
import time
import tkinter as tk
from src.firmware.quadruped_motion import QuadrupedMotion, SERVO_NAMES


class LiveRobot(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Félix · simulación de 4 servos")
        self.geometry("760x520")
        self.robot = QuadrupedMotion()
        self.canvas = tk.Canvas(self, bg="#101827", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        controls = tk.Frame(self); controls.pack(fill="x")
        for label, command in (("Caminar", lambda: self.robot.command("walk", .7)),
                               ("Parar", lambda: self.robot.command("stop")),
                               ("Sentarse", lambda: self.robot.command("sit"))):
            tk.Button(controls, text=label, command=command).pack(side="left", padx=8, pady=8)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.animate()

    def animate(self):
        state = self.robot.update()
        self.canvas.delete("all")
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        cx, cy = w / 2, h / 2 - 20
        self.canvas.create_oval(cx - 150, cy - 55, cx + 150, cy + 55, fill="#d19a66", outline="#f5c58b", width=3)
        self.canvas.create_oval(cx + 115, cy - 48, cx + 190, cy + 25, fill="#d19a66", outline="#f5c58b", width=3)
        self.canvas.create_polygon(cx + 130, cy - 40, cx + 145, cy - 90, cx + 165, cy - 42, fill="#d19a66")
        self.canvas.create_polygon(cx + 165, cy - 42, cx + 190, cy - 88, cx + 195, cy - 20, fill="#d19a66")
        self.canvas.create_text(20, 20, anchor="nw", fill="white", text="4 SERVOS · " + state["mode"].upper(), font=("Arial", 16, "bold"))
        positions = [(cx - 105, cy + 35, "front_left"), (cx + 70, cy + 35, "front_right"),
                     (cx - 105, cy - 35, "rear_left"), (cx + 70, cy - 35, "rear_right")]
        for x, y, name in positions:
            angle = state["legs"][name]["angle"]
            rad = math.radians(angle - 90)
            dx, dy = math.sin(rad) * 22, 65 + math.cos(rad) * 12
            self.canvas.create_line(x, y, x + dx, y + dy, fill="#68d391", width=12)
            self.canvas.create_oval(x + dx - 8, y + dy - 8, x + dx + 8, y + dy + 8, fill="#68d391")
            self.canvas.create_text(x, y + 85, fill="white", text=f"{name}: {angle}°", font=("Arial", 9))
        self.after(40, self.animate)

    def close(self):
        self.robot.command("stop"); self.robot.deinit(); self.destroy()


if __name__ == "__main__":
    if os.environ.get("DISPLAY"):
        LiveRobot().mainloop()
    else:
        # Modo vivo de terminal para servidores sin escritorio gráfico.
        robot = QuadrupedMotion(); robot.command("walk", .7)
        try:
            for _ in range(40):
                state = robot.update()
                short = {"front_left": "FL", "front_right": "FR", "rear_left": "RL", "rear_right": "RR"}
                values = " | ".join(f"{short[n]}:{v['angle']:3d}°" for n, v in state["legs"].items())
                print("\r" + values, end="", flush=True)
                time.sleep(.08)
            print()
        finally:
            robot.deinit()
