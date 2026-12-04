
import tkinter as tk
from tkinter import messagebox
import re

from client import MCPCalculatorClient


class Calculator:

    def __init__(self, root):
        self.root = root
        self.root.title("MCP Calculator")
        self.root.geometry("360x530")
        self.root.resizable(False, False)
        self.root.configure(bg="#20242D")

        self.expression = ""
        self.result_shown = False
        self.error_state = False

        self.client = None
        self.display = tk.StringVar(value="0")

        try:
            self.client = MCPCalculatorClient()
        except Exception as error:
            messagebox.showerror("MCP Connection Error", str(error))
            self.root.destroy()
            return

        self.create_ui()
        self.root.bind("<Key>", self.keyboard_input)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    # ---------------- UI ----------------

    def create_ui(self):

        tk.Label(
            self.root,
            text="MCP CALCULATOR",
            font=("Arial", 18, "bold"),
            bg="#20242D",
            fg="white"
        ).pack(pady=15)

        tk.Entry(
            self.root,
            textvariable=self.display,
            font=("Arial", 25),
            justify="right",
            state="readonly",
            readonlybackground="#11151C",
            fg="white",
            bd=0
        ).pack(fill="x", padx=15, ipady=25)

        frame = tk.Frame(self.root, bg="#20242D")
        frame.pack(expand=True, fill="both", padx=10, pady=15)

        buttons = [
            ["AC", "⌫", "%", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["±", "0", ".", "="]
        ]

        for r, row in enumerate(buttons):

            for c, value in enumerate(row):

                if value == "=":
                    color = "#2563EB"
                elif value == "AC":
                    color = "#DC2626"
                elif value in ["+", "−", "×", "÷", "%"]:
                    color = "#374151"
                else:
                    color = "#303640"

                tk.Button(
                    frame,
                    text=value,
                    font=("Arial", 18, "bold"),
                    bg=color,
                    fg="white",
                    activebackground="#4B5563",
                    activeforeground="white",
                    bd=0,
                    command=lambda v=value: self.press(v)
                ).grid(
                    row=r,
                    column=c,
                    padx=4,
                    pady=4,
                    sticky="nsew"
                )

        for r in range(5):
            frame.rowconfigure(r, weight=1)

        for c in range(4):
            frame.columnconfigure(c, weight=1)

        tk.Label(
            self.root,
            text="Powered by MCP Server",
            font=("Arial", 9),
            bg="#20242D",
            fg="#9CA3AF"
        ).pack(pady=5)

    # ---------------- Button Handler ----------------

    def press(self, value):

        if value == "AC":
            self.clear()

        elif value == "⌫":
            self.backspace()

        elif value == "=":
            self.calculate()

        elif value == "±":
            self.change_sign()

        elif value == ".":
            self.add_decimal()

        elif value == "%":
            self.add_percentage()

        elif value in ["+", "−", "×", "÷"]:
            self.add_operator(value)

        elif value.isdigit():
            self.add_digit(value)

    # ---------------- Number Input ----------------

    def add_digit(self, digit):

        if self.error_state or self.result_shown:
            self.clear()

        self.expression += digit
        self.update_display()

    def add_decimal(self):

        if self.error_state or self.result_shown:
            self.clear()

        current = re.split(r"[+−×÷%]", self.expression)[-1]

        if "." not in current:

            if not current:
                self.expression += "0"

            self.expression += "."

        self.update_display()

    # ---------------- Operators ----------------

    def add_operator(self, operator):

        if self.error_state:
            return

        if self.result_shown:
            self.result_shown = False

        if not self.expression:

            if operator == "−":
                self.expression = "−"
            else:
                return

        elif self.expression[-1] in ["+", "−", "×", "÷"]:

            self.expression = self.expression[:-1] + operator

        elif self.expression[-1] == "%":

            self.expression += operator

        else:

            self.expression += operator

        self.update_display()

    # ---------------- Percentage ----------------

    def add_percentage(self):

        if self.error_state or self.result_shown:
            return

        if self.expression and self.expression[-1].isdigit():
            self.expression += "%"
            self.update_display()

    # ---------------- Sign Change ----------------

    def change_sign(self):

        if not self.expression or self.error_state:
            return

        if self.result_shown:
            self.expression = "-" + self.expression
            self.result_shown = False
            self.update_display()
            return

        match = re.search(r"(\d+(?:\.\d*)?)$", self.expression)

        if match:

            start = match.start()
            number = match.group()
            before = self.expression[:start]

            if before.endswith("−"):
                before = before[:-1]
            else:
                before += "−"

            self.expression = before + number
            self.update_display()

    # ---------------- Backspace ----------------

    def backspace(self):

        if self.error_state or self.result_shown:
            self.clear()
            return

        self.expression = self.expression[:-1]
        self.update_display()

    def update_display(self):

        self.display.set(
            self.expression if self.expression else "0"
        )

    # ---------------- MCP Operations ----------------

    def mcp_operation(self, operator, a, b):

        tools = {
            "+": "add",
            "-": "subtract",
            "*": "multiply",
            "/": "divide"
        }

        return self.client.calculate(
            tools[operator],
            a,
            b
        )

    # ---------------- Tokenizer ----------------

    def tokenize(self, expression):

        expression = (
            expression
            .replace("−", "-")
            .replace("×", "*")
            .replace("÷", "/")
            .replace(" ", "")
        )

        pattern = r"\d+(?:\.\d*)?|\.\d+|[+\-*/%]"

        tokens = re.findall(pattern, expression)

        if "".join(tokens) != expression:
            raise ValueError("Invalid expression")

        return tokens

    # ---------------- Left To Right Calculation ----------------

    def calculate_expression(self, tokens):

        if not tokens:
            raise ValueError("Empty expression")

        if not re.fullmatch(r"\d+(?:\.\d*)?|\.\d+", tokens[0]):
            raise ValueError("Invalid expression")

        result = float(tokens[0])
        i = 1

        while i < len(tokens):

            operator = tokens[i]

            # Percentage calculation using MCP
            if operator == "%":

                result = self.client.calculate(
                    "percentage",
                    result
                )

                i += 1
                continue

            if operator not in ["+", "-", "*", "/"]:
                raise ValueError("Invalid operator")

            if i + 1 >= len(tokens):
                raise ValueError("Missing number")

            number = tokens[i + 1]

            if not re.fullmatch(r"\d+(?:\.\d*)?|\.\d+", number):
                raise ValueError("Invalid number")

            number = float(number)

            # Left-to-right MCP calculation
            result = self.mcp_operation(
                operator,
                result,
                number
            )

            i += 2

        return result

    # ---------------- Equals ----------------

    def calculate(self):

        if not self.expression or self.error_state:
            return

        try:

            tokens = self.tokenize(self.expression)

            result = self.calculate_expression(tokens)

            result = round(float(result), 12)

            if result == float("inf") or result == float("-inf"):
                raise ValueError("Invalid result")

            if result.is_integer():
                result_text = str(int(result))
            else:
                result_text = f"{result:.12g}"

            self.expression = result_text
            self.display.set(result_text)

            self.result_shown = True

        except Exception as error:

            print("Calculator Error:", error)

            self.display.set("Error")
            self.expression = ""
            self.error_state = True

    # ---------------- Clear ----------------

    def clear(self):

        self.expression = ""
        self.result_shown = False
        self.error_state = False

        self.update_display()

    # ---------------- Keyboard ----------------

    def keyboard_input(self, event):

        key = event.char

        key_map = {
            "*": "×",
            "/": "÷",
            "-": "−"
        }

        if key in "0123456789":
            self.press(key)

        elif key == ".":
            self.press(".")

        elif key in ["+", "-", "*", "/"]:
            self.press(key_map.get(key, key))

        elif key == "%":
            self.press("%")

        elif event.keysym in ["Return", "KP_Enter"]:
            self.press("=")

        elif event.keysym == "BackSpace":
            self.press("⌫")

        elif event.keysym == "Escape":
            self.press("AC")

    # ---------------- Close ----------------

    def close(self):

        try:
            if self.client:
                self.client.close()

        except Exception as error:
            print("Closing Error:", error)

        finally:
            self.root.destroy()


# ---------------- Main ----------------

if __name__ == "__main__":

    root = tk.Tk()
    app = Calculator(root)

    if app.client is not None:
        root.mainloop()
