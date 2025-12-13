import os
import logging
from godirect import GoDirect, GoDirectDevice
from flaskr.server_error import DiviceNotFoundError, NoDeviceConnected

class GoDirectDataCollector:
    """
    Collects measurement data from GoDirect devices and stores them in a TXT file.
    Each line: SensorName;Value;PosX;PosY;PosZ
    """

    def __init__(self, device_threshold: int = -100, num_measurements: int = 1, period: int = 100) -> None:
        self.__file_path = os.path.join(os.path.expanduser("~"), "Desktop", "Messwerte.txt")
        self.__delete_file()

        self.__device_threshold = device_threshold
        self.__num_measurements = num_measurements
        self.__period = period

        self.__godirect: GoDirect = GoDirect(use_ble=True, use_usb=True)
        self.__device: GoDirectDevice = None
        self.__sensors: list = []

        self.__sensor_names: list = []
        self.__values: list = []
        self.__pos_x: list = []
        self.__pos_y: list = []
        self.__pos_z: list = []

        self.__is_connected: bool = self.connect_to_device()
        logging.basicConfig()

    def __delete_file(self):
        """Deletes the TXT file if it exists"""
        if os.path.exists(self.__file_path):
            os.remove(self.__file_path)

    def connect_to_device(self) -> bool:
        print("[MEASUREMENT] Searching...", flush=True, end="")
        self.__device = self.__godirect.get_device(threshold=self.__device_threshold)

        if self.__device and self.__device.open(auto_start=False):
            print("\n[MEASUREMENT] Connecting...")
            print("[MEASUREMENT] Connected to " + self.__device.name)
            return True

        raise DiviceNotFoundError("No GoDirect device found or connection failed")

    def start_reading(self) -> None:
        if self.__device:
            self.__device.enable_sensors([1, 2, 3])
            self.__device.start(period=self.__period)
            print("[MEASUREMENT] Start reading...\n")
            self.__sensors = self.__device.get_enabled_sensors()
        else:
            raise NoDeviceConnected("No device connected to start reading")

    def collect_data(self, positions: tuple) -> None:
        """Collect measurements and save sensor name, value, and coordinates"""
        x, y, z = positions

        for i in range(1, self.__num_measurements + 1):
            if self.__device.read():
                for sensor in self.__sensors:
                    val_list = sensor.values
                    if val_list:
                        # Wenn nur ein Wert, in Liste umwandeln
                        if isinstance(val_list, (int, float)):
                            val_list = [val_list]

                        for val in val_list:
                            print(f"[MEASUREMENT]{i}: {sensor.sensor_description} -> {val} @ Pos=({x}, {y}, {z})")
                            self.__sensor_names.append(sensor.sensor_description)
                            self.__values.append(val)
                            self.__pos_x.append(x)
                            self.__pos_y.append(y)
                            self.__pos_z.append(z)

                    sensor.clear()

    def stop_device(self) -> None:
        if self.__device:
            self.__device.stop()
            self.__device.close()

    def save_data(self) -> None:
        if not self.__values:
            print("[MEASUREMENT] No data to save.")
            return

        with open(self.__file_path, "w") as f:
            f.write("SensorName;Value;PosX;PosY;PosZ\n")
            for name, val, x, y, z in zip(self.__sensor_names, self.__values, self.__pos_x, self.__pos_y, self.__pos_z):
                f.write(f"{name};{val};{x};{y};{z}\n")

        print(f"\n[MEASUREMENT] Data successfully saved to:\n{self.__file_path}")

    def quit(self) -> None:
        self.__godirect.quit()

    def start(self) -> None:
        if self.__is_connected:
            self.start_reading()

    def stop(self) -> None:
        if self.__is_connected:
            self.stop_device()
            self.save_data()
            self.quit()

    def run(self, positions: tuple) -> None:
        if self.__is_connected:
            self.collect_data(positions)
