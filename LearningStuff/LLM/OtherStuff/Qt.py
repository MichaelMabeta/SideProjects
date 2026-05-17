from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt
import sys

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Create a colored widget to visualize the space
        central = QWidget()
        central.setStyleSheet("background-color: lightblue;")
        
        # Add a label to see centering
        label = QLabel("I am the CENTRAL content!")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout = QVBoxLayout()
        layout.addWidget(label)
        central.setLayout(layout)
        
        # THIS IS THE MAGIC:
        self.setCentralWidget(central)
        # The blue widget now FILLS the central area
        
        # Add other window components to see boundaries
        self.setMenuBar(self.createMenuBar())
        self.statusBar().showMessage("Ready")
        
        self.setWindowTitle("PySide6 - Central Widget Demo")
        self.resize(400, 300)
        
    def createMenuBar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        edit_menu = menubar.addMenu("Edit")
        return menubar

# Run the application
app = QApplication(sys.argv)
window = Window()
window.show()

# Watch what happens when you resize the window!
# The blue area (central widget) automatically adjusts
sys.exit(app.exec())