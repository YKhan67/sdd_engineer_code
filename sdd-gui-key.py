#!/usr/bin/env python3
"""sdd-gui-key.py — Tkinter GUI mirroring sdd_key.html + sddUI.js."""

import tkinter as tk
from tkinter import ttk, messagebox

from sdd_password_calculator import BRANDS, create_sdd_engineer_code


class SDDKeyGenerator(tk.Tk):
    PAD = 8

    def __init__(self):
        super().__init__()
        self.title("SDD Key Generator")
        self.resizable(False, False)

        self.vin_var    = tk.StringVar()
        self.seed_var   = tk.StringVar()
        
        # Default to the full name "Jaguar"
        self.brand_var  = tk.StringVar(value="Jaguar") 
        self.option_var = tk.StringVar()

        # Map display names to brand codes
        self._brand_map = {info["label"]: code for code, info in BRANDS.items()}
        self._option_map = {}   # display string -> option key

        self._build_widgets()
        self._on_brand_change()
        self.bind("<Return>", lambda _e: self._generate())
        self.bind("<Escape>", lambda _e: self.destroy())

    # -- layout ------------------------------------------------------------
    def _build_widgets(self):
        frm = ttk.Frame(self, padding=self.PAD * 2)
        frm.grid(row=0, column=0, sticky="nsew")

        ttk.Label(frm, text="SDD Key Generator",
                  font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, self.PAD * 2), sticky="w")

        ttk.Label(frm, text="VIN (full or last 6 digits):").grid(
            row=1, column=0, sticky="w", pady=(0, 2))
        ttk.Entry(frm, textvariable=self.vin_var, width=34).grid(
            row=2, column=0, columnspan=2, sticky="we", pady=(0, self.PAD))

        ttk.Label(frm, text="Seed:").grid(
            row=3, column=0, sticky="w", pady=(0, 2))
        ttk.Entry(frm, textvariable=self.seed_var, width=34).grid(
            row=4, column=0, columnspan=2, sticky="we", pady=(0, self.PAD))

        ttk.Label(frm, text="Brand:").grid(
            row=5, column=0, sticky="w", pady=(0, 2))
            
        # Populate Combobox with the full labels ("Jaguar", "Land Rover")
        self.brand_box = ttk.Combobox(
            frm, textvariable=self.brand_var, state="readonly", width=32,
            values=list(self._brand_map.keys())) 
        self.brand_box.grid(row=6, column=0, columnspan=2,
                            sticky="we", pady=(0, self.PAD))
        self.brand_box.bind("<<ComboboxSelected>>",
                            lambda _e: self._on_brand_change())

        ttk.Label(frm, text="Access Option:").grid(
            row=7, column=0, sticky="w", pady=(0, 2))
        self.option_box = ttk.Combobox(
            frm, textvariable=self.option_var, state="readonly", width=32)
        self.option_box.grid(row=8, column=0, columnspan=2,
                             sticky="we", pady=(0, self.PAD * 2))
        self.option_box.bind("<<ComboboxSelected>>",
                             lambda _e: self._clear_result())

        ttk.Button(frm, text="Generate Password",
                   command=self._generate).grid(
            row=9, column=0, columnspan=2, sticky="we")

        ttk.Separator(frm, orient="horizontal").grid(
            row=10, column=0, columnspan=2, sticky="we", pady=self.PAD * 2)

        self.result_header_var = tk.StringVar()
        ttk.Label(frm, textvariable=self.result_header_var).grid(
            row=11, column=0, columnspan=2, sticky="w")

        self.result_var = tk.StringVar()
        ttk.Label(frm, textvariable=self.result_var,
                  font=("Courier New", 18),
                  foreground="#0a6b0a").grid(
            row=12, column=0, columnspan=2, sticky="w")

        self.copy_btn = ttk.Button(frm, text="Copy",
                                   command=self._copy, state="disabled")
        self.copy_btn.grid(row=13, column=0, columnspan=2, sticky="we",
                           pady=(self.PAD, 0))

        frm.columnconfigure(0, weight=1)

    # -- behaviour ---------------------------------------------------------
    def _on_brand_change(self):
        brand_label = self.brand_var.get()
        code = self._brand_map.get(brand_label, "JAG")
        
        options = BRANDS.get(code, {}).get("options", {})   # {key: name}
        
        # Format the options as "NAME (KEY)" exactly like sddUI.js does
        displays = [f"{name} ({key})" for key, name in options.items()]
        self._option_map = {f"{name} ({key})": key
                            for key, name in options.items()}
        
        self.option_box["values"] = displays

        default_key = "CR" if code == "JAG" else "CP"
        default_display = next(
            (d for d, k in self._option_map.items() if k == default_key),
            displays[0] if displays else "",
        )
        self.option_var.set(default_display)
        self._clear_result()

    def _generate(self):
        vin    = self.vin_var.get()
        seed   = self.seed_var.get()
        
        brand_label = self.brand_var.get()
        brand_code = self._brand_map.get(brand_label, "JAG")
        
        option = self._option_map.get(self.option_var.get(),
                                      self.option_var.get())

        result = create_sdd_engineer_code(seed, vin, brand_code, option)
        if result["error"]:
            messagebox.showerror("SDD Key Generator", result["error"],
                                 parent=self)
            self._clear_result()
            return

        # Mirror sddUI.js: switch brand and remap option if VIN dictates.
        if result["brand"] != brand_code:
            new_label = BRANDS[result["brand"]]["label"]
            self.brand_var.set(new_label)
            self._on_brand_change()

        used_key = result["accessOption"]
        for display, key in self._option_map.items():
            if key == used_key:
                self.option_var.set(display)
                break

        self.result_header_var.set(
            f"Password for VIN ending in {result['seedVin']}:")
        self.result_var.set(result["password"])
        self.copy_btn.configure(state="normal")

    def _copy(self):
        value = self.result_var.get()
        if value:
            self.clipboard_clear()
            self.clipboard_append(value)
            self.update_idletasks()

    def _clear_result(self):
        self.result_header_var.set("")
        self.result_var.set("")
        self.copy_btn.configure(state="disabled")


if __name__ == "__main__":
    SDDKeyGenerator().mainloop()