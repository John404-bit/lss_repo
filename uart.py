import serial

PORT = "/dev/tty.usbmodem11301"  # kommer an på system; på Windows typisk "COM3"
BAUD = 9600

class UARTReader: #Class kan ignores fordi det skal integreres efter def __init__, i class LSSController
    def __init__(self, port=PORT, baud=BAUD):
        try:
            self.ser = serial.Serial(port, baud, timeout=1)
            self.sensors_ok = True
        except serial.SerialException:
            # Hvis vi ikke kan åbne porten, markerer vi sensorer som fejl
            self.ser = None
            self.sensors_ok = False

    def read_value(self):
        if self.ser is None:
            return None

        line = self.ser.readline()   # vi læser én linje fra serial-porten
        if not line:
            return None

        try:
            value = float(line.decode().strip())
            return value
        except ValueError:
            # Hvis linjen ikke kan konverteres til tal, ignorerer vi den
            return None
