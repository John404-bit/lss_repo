import serial

PORT = "/dev/tty.usbmodem11301" #kommer and på det system, på windows er det typisk COM3 eller lignende
BAUD = 9600

def main():
    with serial.Serial(PORT, BAUD, timeout=1) as ser:
        while True:
            line = ser.readline()  # vi læser data
          
            pass

if __name__ == "__main__":
    main()