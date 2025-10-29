import threading
import queue
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from tkinter.filedialog import askopenfilename
from tkinter.filedialog import asksaveasfilename

import serial
import serial.tools.list_ports
import datetime
from bitarray import bitarray
import tksheet

import log_reader_packet
import instruction_reader_monkey
import conversions


class SerialTerminalApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Tiny Serial Terminal")
        self.geometry("900x560")

        # State
        self.ser = None
        self.reader_thread = None
        self.stop_event = threading.Event()
        self.msg_queue = queue.Queue()
        self.parsed_queue = queue.Queue()
        
        # prepare a dict for the specifications
        self.spec_dict = {}
        
        self.mvb = log_reader_packet.MVBStreamParser()

        # --- Notebook (tabs) ---
        self.nb = ttk.Notebook(self)
        self.nb.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Tabs
        self.term_tab = ttk.Frame(self.nb)
        self.auto_tab = ttk.Frame(self.nb)
        self.parsed_tab = ttk.Frame(self.nb)
        self.converted_tab = ttk.Frame(self.nb)
        self.specifications_tab = ttk.Frame(self.nb)
        

        self.nb.add(self.term_tab, text="Terminal")
        self.nb.add(self.auto_tab, text="Auto Sender")
        self.nb.add(self.parsed_tab, text="Parsed Data")
        self.nb.add(self.converted_tab, text="Converted Data")
        self.nb.add(self.specifications_tab, text="Specifications")

        # Build each tab
        self._build_terminal_tab(self.term_tab)
        self._build_auto_tab(self.auto_tab)
        self._build_parsed_tab(self.parsed_tab)
        self._build_converted_tab(self.converted_tab)
        self._build_specifications_tab(self.specifications_tab)

        # Populate ports and start polling queue
        self.refresh_ports()
        self.after(50, self.drain_queue)

        # Clean shutdown
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ===================== Terminal tab =====================
    def _build_terminal_tab(self, parent):
        # --- Top bar: port/baud/connect ---
        top = ttk.Frame(parent, padding=6)
        top.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(top, text="Port:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar()
        self.port_box = ttk.Combobox(top, textvariable=self.port_var, width=18, state="readonly")
        self.port_box.pack(side=tk.LEFT, padx=(2, 8))

        self.refresh_btn = ttk.Button(top, text="Refresh", command=self.refresh_ports)
        self.refresh_btn.pack(side=tk.LEFT)

        ttk.Label(top, text="Baud:").pack(side=tk.LEFT, padx=(10, 0))
        self.baud_var = tk.StringVar(value="115200")
        self.baud_box = ttk.Combobox(top, textvariable=self.baud_var, width=10, values=[
            "300","600","1200","2400","4800","9600","19200","38400","57600","115200","230400","460800","921600"
        ])
        self.baud_box.pack(side=tk.LEFT, padx=(2, 8))

        self.crlf_var = tk.StringVar(value="CRLF")
        self.crlf_menu = ttk.Combobox(top, textvariable=self.crlf_var, width=7, state="readonly",
                                      values=["CRLF", "CR", "LF", "None"])
        self.crlf_menu.pack(side=tk.LEFT, padx=(10, 8))

        self.connect_btn = ttk.Button(top, text="Connect", command=self.connect)
        self.connect_btn.pack(side=tk.LEFT, padx=(4, 2))
        self.disconnect_btn = ttk.Button(top, text="Disconnect", command=self.disconnect, state=tk.DISABLED)
        self.disconnect_btn.pack(side=tk.LEFT, padx=(2, 2))

        # --- Output area ---
        self.output = ScrolledText(parent, wrap=tk.NONE, height=20)
        self.output.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))
        self.output.configure(state=tk.DISABLED)

        # --- Bottom input bar ---
        bottom = ttk.Frame(parent, padding=6)
        bottom.pack(side=tk.BOTTOM, fill=tk.X)

        ttk.Label(bottom, text="Send:").pack(side=tk.LEFT)
        self.input_var = tk.StringVar()
        self.input_entry = ttk.Entry(bottom, textvariable=self.input_var)
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))
        self.input_entry.bind("<Return>", self.on_send)

        self.send_btn = ttk.Button(bottom, text="Send", command=self.on_send)
        self.send_btn.pack(side=tk.RIGHT)

    # ===================== Auto Sender tab =====================
    def _build_auto_tab(self, parent):
        frame = ttk.Frame(parent, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Command input
        row1 = ttk.Frame(frame)
        row1.pack(fill=tk.X, pady=4)
        ttk.Label(row1, text="Command:").pack(side=tk.LEFT)
        self.auto_cmd_var = tk.StringVar()
        self.auto_cmd_entry = ttk.Entry(row1, textvariable=self.auto_cmd_var)
        self.auto_cmd_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 8))

        # EOL choice for auto
        ttk.Label(row1, text="EOL:").pack(side=tk.LEFT, padx=(4, 0))
        self.auto_eol_var = tk.StringVar(value="CRLF")
        self.auto_eol_menu = ttk.Combobox(row1, textvariable=self.auto_eol_var, width=7, state="readonly",
                                          values=["CRLF", "CR", "LF", "None"])
        self.auto_eol_menu.pack(side=tk.LEFT)

        # Refresh rate
        row2 = ttk.Frame(frame)
        row2.pack(fill=tk.X, pady=4)
        ttk.Label(row2, text="Refresh rate (s):").pack(side=tk.LEFT)
        self.auto_rate_var = tk.DoubleVar(value=1.0)
        self.auto_rate_spin = ttk.Spinbox(
            row2, from_=0.1, to=3600.0, increment=0.1, textvariable=self.auto_rate_var, width=8
        )
        self.auto_rate_spin.pack(side=tk.LEFT, padx=(6, 12))

        # Start/Stop
        self.auto_start_btn = ttk.Button(row2, text="Start", command=self.auto_start)
        self.auto_start_btn.pack(side=tk.LEFT, padx=(0, 6))
        self.auto_stop_btn = ttk.Button(row2, text="Stop", command=self.auto_stop, state=tk.DISABLED)
        self.auto_stop_btn.pack(side=tk.LEFT)

        # Status
        self.auto_status_var = tk.StringVar(value="Idle")
        ttk.Label(frame, textvariable=self.auto_status_var).pack(anchor="w", pady=(6, 10))

        # A small note
        note = ("Tip: Auto Sender reuses the active connection.\n"
                "Output will appear in the Terminal tab.")
        ttk.Label(frame, text=note).pack(anchor="w")

        # Internal state for scheduler
        self.auto_running = False
        self.auto_after_id = None
    
     # ===================== Parsed Data tab =====================
    def _build_parsed_tab(self, parent):

        frame = ttk.Frame(parent, padding=6)
        frame.pack(fill=tk.BOTH, expand=True)

        self.sheet = tksheet.Sheet(frame)
        self.sheet.pack(fill=tk.BOTH, expand=True)

        # Start empty
        self.sheet.headers(["Timestamp", "Port", "Fresh (ms)","Values", "Status", "headers", "conval"])
        self.sheet.enable_bindings((
            "single_select",
            "row_select",
            "column_select",
            "arrowkeys",
            "copy",
            "rc_insert_row",
            "rc_delete_row",
        ))

        # Maintain a dict of parsed data (timestamp → row values)
        self.parsed_rows = []

    def _build_converted_tab(self, parent):
        frame = ttk.Frame(parent, padding=6)
        frame.pack(fill=tk.BOTH, expand=True)

        self.sheet_converted = tksheet.Sheet(frame)
        self.sheet_converted.pack(fill=tk.BOTH, expand=True)

        self.sheet_converted.headers([])
        self.sheet_converted.set_header_height_pixels(50)
        self.sheet_converted.enable_bindings((
            "single_select",
            "row_select",
            "column_select",
            "arrowkeys",
            "copy",
            "rc_insert_row",
            "rc_delete_row",
        ))

        self.converted_rows = []


    # ===================== Specifications tab =====================
    def _build_specifications_tab(self, parent):
        frame = ttk.Frame(parent, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        def create_labels(master, name, row, column):
            tk.Label(
                master,
                text=name
                ).grid(row = row, column = column)

        self.inst_labels = [
            "Specifications file path (.xlsx): ",
            "Sheet Name: ",
            "Variable: ",
            "Port Nr: ",
            "Byte offset: ",
            "Bit offset: ",
            "Datatype: ",
            "Save as (.csv): "    
        ]
        for row, name in enumerate(self.inst_labels):
            create_labels(frame ,name , row , 10)

        self.inst_entries = {}
        def create_entries(master, varname, row, column):
            self.inst_entries[varname] = tk.Entry(
            master,
            width = 90)
            self.inst_entries[varname].grid(row = row, column = column)
            
        for row, varname in enumerate(self.inst_labels):
            create_entries(frame, varname, row, 11)

        def choose_file(label: str, entry: dict):
            x = askopenfilename()
            entry[label].insert(0, x)

        tk.Button(
            frame,
            text="choose",
            command = lambda: choose_file(self.inst_labels[0], self.inst_entries)
            ).grid(row = 0, column = 12)
        
        def create_file(label: str, entry: dict):
            x = asksaveasfilename()
            entry[label].insert(0,x)
            
        tk.Button(
            frame,
            text="choose",
            command = lambda: create_file(self.inst_labels[7], self.inst_entries)
            ).grid(row = 7, column = 12)
            
        def run_instructions(self):
            input = []
            for x in self.inst_labels:
                input.append(str(self.inst_entries[x].get()))
                print(self.inst_entries[x].get())
            temp = input[1]
            temp = temp.split(',')
            temp = [x.strip() for x in temp]
            input[1] = temp
            self.save_file_as = input.pop()
            print("inputs: ", input , "\n\n")
            self.spec_dict = instruction_reader_monkey.run_app(input, self.save_file_as)


        tk.Button(
            frame,
            text="Build Instructions File",
            pady=10,
            command = lambda: run_instructions(self)
            ).grid(row = 11, column = 10)
        
        def load_config(entry):
            path = askopenfilename()
            f = open(path)
            lines = f.readlines()

            for n, label in enumerate(entry.keys()):
                entry[label].insert(0, lines[n].strip())
        
        tk.Button(
            frame,
            text="Load Config",
            pady=10,
            command = lambda: load_config(self.inst_entries)
            ).grid(row = 11, column = 12)
        


    # ===================== Common helpers =====================
    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_box["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    def set_connected_ui(self, connected: bool):
        self.connect_btn.configure(state=tk.DISABLED if connected else tk.NORMAL)
        self.disconnect_btn.configure(state=tk.NORMAL if connected else tk.DISABLED)
        self.port_box.configure(state="disabled" if connected else "readonly")
        self.baud_box.configure(state="disabled" if connected else "normal")
        self.crlf_menu.configure(state="disabled" if connected else "readonly")
        # Auto tab buttons reflect connection + run state
        self._sync_auto_buttons()

    def _sync_auto_buttons(self):
        connected = self.ser is not None and self.ser.is_open
        if self.auto_running and connected:
            self.auto_start_btn.configure(state=tk.DISABLED)
            self.auto_stop_btn.configure(state=tk.NORMAL)
        elif connected:
            self.auto_start_btn.configure(state=tk.NORMAL)
            self.auto_stop_btn.configure(state=tk.DISABLED)
        else:
            self.auto_start_btn.configure(state=tk.DISABLED)
            self.auto_stop_btn.configure(state=tk.DISABLED)

    def append_text(self, text: str):
        self.output.configure(state=tk.NORMAL)
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.output.configure(state=tk.DISABLED)

    def _update_table(self):
        # Keep table at max 40 rows
        if len(self.parsed_rows) > 40:
            self.parsed_rows = self.parsed_rows[-40:]
        self.sheet.set_sheet_data(self.parsed_rows)
        self.sheet.set_all_cell_sizes_to_text()
        self.sheet.refresh()

        if len(self.converted_rows) > 40:
            self.converted_rows = self.converted_rows[-40:]
    
        #timestamps, headers_list, values_list = zip(*self.converted_rows)

        if hasattr(self.sheet_converted, "data") and not self.sheet_converted.data:
            self.sheet_converted.set_all_cell_sizes_to_text()
            port = 2502
            self.sheet_converted.headers(list(zip(*self.spec_dict[port]))[0])
            self.sheet_converted.set_all_cell_sizes_to_text()

        self.sheet_converted.set_sheet_data(self.converted_rows)
        
        self.sheet_converted.refresh()

    # ===================== Serial lifecycle =====================
    def connect(self):
        port = self.port_var.get().strip()
        if not port:
            messagebox.showwarning("Serial", "Please select a port.")
            return
        try:
            baud = int(self.baud_var.get())
        except ValueError:
            messagebox.showwarning("Serial", "Invalid baud rate.")
            return

        try:
            self.ser = serial.Serial(
                port=port,
                baudrate=baud,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.2,
                write_timeout=1.0,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False,
            )
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
        except serial.SerialException as e:
            messagebox.showerror("Serial", f"Could not open {port}\n\n{e}")
            self.ser = None
            return

        self.set_connected_ui(True)
        self.append_text(f"[Connected to {port} @ {baud} baud]\n")
        self.stop_event.clear()
        self.reader_thread = threading.Thread(target=self.reader_loop, daemon=True)
        self.reader_thread.start()
        self.input_entry.focus_set()

    def disconnect(self):
        # Stop auto sender first
        self.auto_stop()

        self.stop_event.set()
        if self.reader_thread and self.reader_thread.is_alive():
            self.reader_thread.join(timeout=1.0)
        self.reader_thread = None
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
        self.set_connected_ui(False)
        self.append_text("[Disconnected]\n")
        self.auto_status_var.set("Idle")

    # ===================== Reader thread =====================
    def reader_loop(self):
        try:
            while not self.stop_event.is_set():
                if not self.ser:
                    break
                try:
                    line = self.ser.readline()  # respects timeout
                except serial.SerialException as e:
                    self.msg_queue.put(f"\n[Serial error: {e}]\n")
                    break
                if line:
                    text = line.decode("utf-8", errors="replace")
                    self.msg_queue.put(text)
        finally:
            self.msg_queue.put("__DISCONNECT_IF_NEEDED__")
            self.parsed_queue.put("__DISCONNECT_IF_NEEDED__")

    # ===================== UI polling =====================
    def drain_queue(self):
        # --- Drain message queue ---
        while True:
            try:
                msg = self.msg_queue.get_nowait()
            except queue.Empty:
                break
            if msg == "__DISCONNECT_IF_NEEDED__":
                self._sync_auto_buttons()
                continue
            self.append_text(msg)


            # If sometimes you get a list like ['dsg 100\r\n'], normalize:
            if isinstance(msg, list):
                lines = msg
            else:
                lines = [msg]

            for line in lines:
                #self.append_text(line)               # raw to terminal
                for blk in self.mvb.feed(line):      # parsed (0..N)
                    self.parsed_queue.put(blk)       # table/DB consumer

        # --- Drain parsed queue ---
        updated = False
        while True:
            try:
                parsed = self.parsed_queue.get_nowait()
            except queue.Empty:
                break
            if parsed == "__DISCONNECT_IF_NEEDED__":
                continue
            ts = parsed.get("timestamp", time.strftime("%H:%M:%S"))
            ts_iso = datetime.datetime.fromtimestamp(ts).isoformat(timespec="milliseconds")
            port = parsed.get("port_dec", "")
            fresh = parsed.get("fresh_ms", "")
            status = parsed.get("status", "")
            values = parsed.get("values_hex","")

            self.parsed_rows.append([ts_iso, port, fresh, values, status])

            def hex_tokens_to_bitarray(tokens: list[str]) -> bitarray:
                bits = bitarray(endian='big')
                for tok in tokens:
                    if tok.startswith("0x"):
                        tok = tok[2:]
                    bits.frombytes(bytes([int(tok, 16)]))
                return bits
            
            def extract_values(bits, specs, port):
                if port not in specs:
                    return [port], [bits]
                info = specs[port]
                messages = []
                headers = []
                for start, header, msg_len, data_type in info:
                    if msg_len > 0:
                        msg = bits[start : start + msg_len]
                    else:
                        msg = bits[start : ]

                    msg = msg.to01()
                    msg = conversions.type_converter(header, data_type, msg)
                    messages.append(msg)
                    headers.append(f"{start} {header}")
                return headers, messages
        
            temp = hex_tokens_to_bitarray(values)

            headers, converted_values  = extract_values(temp, self.spec_dict, port)
            headers.append("timestamp")
            headers.append("Port")
            converted_values.append(ts_iso)
            converted_values.append(port)

            self.converted_rows.append(converted_values)
            updated = True

        if updated:
            self._update_table()

        # Schedule next drain
        self.after(50, self.drain_queue)

    # ===================== Manual send (Terminal tab) =====================
    def on_send(self, event=None):
        data = self.input_var.get()
        if not data:
            return
        if not self.ser or not self.ser.is_open:
            messagebox.showinfo("Serial", "Not connected.")
            return

        # Determine line ending
        ending = self.crlf_var.get()
        suffix = {"CRLF": "\r\n", "CR": "\r", "LF": "\n", "None": ""}[ending]

        try:
            self.ser.write((data + suffix).encode("utf-8"))
            self.ser.flush()
        except serial.SerialTimeoutException:
            self.append_text("[Write timeout]\n")
        except serial.SerialException as e:
            self.append_text(f"[Serial error: {e}]\n")
        finally:
            self.input_var.set("")  # clear input

    # ===================== Auto Sender logic (Auto tab) =====================
    def auto_start(self):
        if not self.ser or not self.ser.is_open:
            messagebox.showinfo("Serial", "Connect to a port first.")
            return
        cmd = self.auto_cmd_var.get()
        if not cmd:
            messagebox.showwarning("Auto Sender", "Please enter a command.")
            return
        try:
            rate_s = float(self.auto_rate_var.get())
        except ValueError:
            messagebox.showwarning("Auto Sender", "Invalid refresh rate.")
            return
        if rate_s <= 0:
            messagebox.showwarning("Auto Sender", "Refresh rate must be > 0.")
            return

        self.auto_running = True
        self.auto_status_var.set(f"Running every {rate_s:.3f} s")
        self._sync_auto_buttons()
        self._schedule_next_send(0)  # fire immediately

    def auto_stop(self):
        self.auto_running = False
        if self.auto_after_id is not None:
            try:
                self.after_cancel(self.auto_after_id)
            except Exception:
                pass
            self.auto_after_id = None
        self.auto_status_var.set("Idle")
        self._sync_auto_buttons()

    def _schedule_next_send(self, delay_ms=None):
        if not self.auto_running:
            return
        if delay_ms is None:
            try:
                delay_ms = int(float(self.auto_rate_var.get()) * 1000)
            except Exception:
                delay_ms = 1000
        self.auto_after_id = self.after(delay_ms, self._auto_send_once)

    def _auto_send_once(self):
        if not (self.ser and self.ser.is_open and self.auto_running):
            self.auto_stop()
            return

        cmd = self.auto_cmd_var.get()
        ending = self.auto_eol_var.get()
        suffix = {"CRLF": "\r\n", "CR": "\r", "LF": "\n", "None": ""}[ending]
        try:
            self.ser.write((cmd + suffix).encode("utf-8"))
            self.ser.flush()
        except serial.SerialTimeoutException:
            self.append_text("[Auto Sender: write timeout]\n")
            self.auto_stop()
            return
        except serial.SerialException as e:
            self.append_text(f"[Auto Sender: serial error: {e}]\n")
            self.auto_stop()
            return

        # Schedule next
        self._schedule_next_send()

    # ===================== Shutdown =====================
    def on_close(self):
        try:
            self.disconnect()
        except Exception:
            pass
        self.destroy()


if __name__ == "__main__":
    # On Windows, enable nice Ctrl+C behavior in console launch
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleCtrlHandler(None, 0)
    except Exception:
        pass
    app = SerialTerminalApp()

    testing = False
    if testing:
        parsed = [{'port_dec': 100, 'port_hex': '0x64', 'fresh_ms': 432, 'fresh_hex': '0x01B0', 'values_hex': ['0x00', '0x00', '0x00', '0x00', '0x00', '0x00', '0x00', '0x00', '0x00', '0x01', '0x00', '0x00', '0x00', '0x00', '0x01', '0xB3'], 'timestamp': 1761575785.1976273}]
        parsed_value = parsed.get("values_hex","")
        temp = hex_tokens_to_bitarray(parsed_value)
        print(temp)

        app.converted_rows = [["2007-12-24T18:21Z", ["header 1", "header 2","header 3000000000000000000000000"], [5252, True,"some data"]]]
        app._update_table()
        time.sleep(1)
        app.converted_rows = [["2007-12-24T18:21Z", ["header 1", "header 2","header 3000000000000000000000000"], [5252, True,"some data"]], ["2007-12-24T18:24Z", ["he5761", "hea657r 2","hea5670000000000"], [52752, True,"some65765 data"]]]
        app._update_table()

    app.mainloop()



    """
    Connected...
    Useful commands:
        svc -a 0x52 -l ab
        svd -a
        pc -S
        dsg <port Nr>
        help
    (Press Ctrl+C to exit)
    """