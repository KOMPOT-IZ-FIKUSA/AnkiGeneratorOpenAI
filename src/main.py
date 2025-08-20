import sys

from PyQt6.QtWidgets import QApplication

from src.app import App


def main():
    qApp = QApplication(sys.argv)

    app = App()
    app.show_appropriate_window()


    code = qApp.exec()
    app.sav.save_all()
    sys.exit(code)



if __name__ == "__main__":
    main()
