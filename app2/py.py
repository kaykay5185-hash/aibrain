import time
import tkinter as tk
from tkinter import messagebox, simpledialog
import pyautogui
import pyperclip

# Safety: Move mouse to top-left corner of screen to abort immediately
pyautogui.FAILSAFE = True


class MacroBuilderApp:

  def __init__(self, root):
    self.root = root
    self.root.title("PC Click & Type Agent")
    self.root.geometry("500x450")
    self.steps = []

    # Step List Display
    self.listbox = tk.Listbox(root, width=65, height=15)
    self.listbox.pack(pady=10, padx=10)

    # Action Buttons Frame
    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=5)

    tk.Button(
        btn_frame, text="1. Pick Screen Click", width=18, command=self.add_click
    ).grid(row=0, column=0, padx=5, pady=5)
    tk.Button(
        btn_frame, text="2. Type Text", width=18, command=self.add_type
    ).grid(row=0, column=1, padx=5, pady=5)
    tk.Button(
        btn_frame, text="3. Copy (Ctrl+C)", width=18, command=self.add_copy
    ).grid(row=1, column=0, padx=5, pady=5)
    tk.Button(
        btn_frame, text="4. Paste (Ctrl+V)", width=18, command=self.add_paste
    ).grid(row=1, column=1, padx=5, pady=5)
    tk.Button(
        btn_frame,
        text="5. Press Enter",
        width=18,
        command=lambda: self.add_key("enter"),
    ).grid(row=2, column=0, padx=5, pady=5)
    tk.Button(
        btn_frame, text="6. Wait (Seconds)", width=18, command=self.add_wait
    ).grid(row=2, column=1, padx=5, pady=5)

    # Control Buttons Frame
    ctrl_frame = tk.Frame(root)
    ctrl_frame.pack(pady=10)

    tk.Button(
        ctrl_frame,
        text="Remove Selected",
        bg="#f8d7da",
        command=self.remove_step,
    ).grid(row=0, column=0, padx=5)
    tk.Button(
        ctrl_frame, text="Clear All", bg="#f8d7da", command=self.clear_steps
    ).grid(row=0, column=1, padx=5)
    tk.Button(
        ctrl_frame,
        text="▶ RUN ALL STEPS",
        bg="#d4edda",
        font=("Arial", 10, "bold"),
        width=18,
        command=self.run_steps,
    ).grid(row=0, column=2, padx=5)

  def add_click(self):
    # Minimizes window and creates a transparent full-screen overlay to capture the exact click
    self.root.withdraw()
    time.sleep(0.2)
    overlay = tk.Toplevel()
    overlay.attributes("-fullscreen", True)
    overlay.attributes("-alpha", 0.25)
    overlay.configure(bg="black")
    overlay.config(cursor="crosshair")

    label = tk.Label(
        overlay,
        text="CLICK ANYWHERE ON SCREEN TO RECORD POSITION",
        fg="white",
        bg="black",
        font=("Arial", 16, "bold"),
    )
    label.pack(pady=50)

    def on_screen_click(event):
      x, y = event.x_root, event.y_root
      overlay.destroy()
      self.root.deiconify()
      self.steps.append({"action": "click", "x": x, "y": y})
      self.listbox.insert(tk.END, f"Click at ({x}, {y})")

    overlay.bind("<Button-1>", on_screen_click)

  def add_type(self):
    text = simpledialog.askstring("Type Text", "Enter text to type:")
    if text is not None:
      self.steps.append({"action": "type", "text": text})
      self.listbox.insert(tk.END, f"Type: '{text}'")

  def add_copy(self):
    self.steps.append({"action": "hotkey", "keys": ["ctrl", "c"]})
    self.listbox.insert(tk.END, "Copy (Ctrl + C)")

  def add_paste(self):
    self.steps.append({"action": "hotkey", "keys": ["ctrl", "v"]})
    self.listbox.insert(tk.END, "Paste (Ctrl + V)")

  def add_key(self, key_name):
    self.steps.append({"action": "key", "key": key_name})
    self.listbox.insert(tk.END, f"Press Key: {key_name.upper()}")

  def add_wait(self):
    sec = simpledialog.askfloat(
        "Wait", "Seconds to wait:", minvalue=0.1, initialvalue=1.0
    )
    if sec is not None:
      self.steps.append({"action": "wait", "seconds": sec})
      self.listbox.insert(tk.END, f"Wait {sec}s")

  def remove_step(self):
    sel = self.listbox.curselection()
    if sel:
      idx = sel[0]
      self.listbox.delete(idx)
      self.steps.pop(idx)

  def clear_steps(self):
    self.listbox.delete(0, tk.END)
    self.steps.clear()

  def run_steps(self):
    if not self.steps:
      messagebox.showwarning("Empty", "Add at least one step first.")
      return

    self.root.withdraw()
    time.sleep(0.5)

    try:
      for step in self.steps:
        act = step["action"]
        if act == "click":
          pyautogui.click(step["x"], step["y"])
        elif act == "type":
          # Clipboard paste supports Unicode; pyautogui.write only handles
          # characters available on the current keyboard layout.
          pyperclip.copy(step["text"])
          pyautogui.hotkey("ctrl", "v")
        elif act == "hotkey":
          pyautogui.hotkey(*step["keys"])
        elif act == "key":
          pyautogui.press(step["key"])
        elif act == "wait":
          time.sleep(step["seconds"])
        time.sleep(0.2)
    except pyautogui.FailSafeException:
      messagebox.showinfo(
          "Stopped", "Automation aborted (mouse moved to corner)."
      )
    finally:
      self.root.deiconify()


if __name__ == "__main__":
  root = tk.Tk()
  app = MacroBuilderApp(root)
  root.mainloop()
