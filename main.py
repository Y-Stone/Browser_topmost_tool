import sys
import os
import subprocess
import ctypes
from PySide6.QtCore import Qt, QSize, QUrl
from PySide6.QtWidgets import (
	QApplication,
	QWidget,
	QMainWindow,
	QLabel,
	QLineEdit,
	QPushButton,
	QComboBox,
	QFileDialog,
	QSpinBox,
	QDoubleSpinBox,
	QGridLayout,
	QHBoxLayout,
	QVBoxLayout,
	QMessageBox,
	QGroupBox,
	QFormLayout,
	QSpacerItem,
	QSizePolicy,
	QSlider,
)

# Win32 topmost helpers
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

_user32 = ctypes.windll.user32 if sys.platform.startswith('win') else None

def set_window_topmost(win: QWidget, make_topmost: bool = True):
	if _user32 is None or win is None:
		return
	hwnd = int(win.winId())
	insert_after = HWND_TOPMOST if make_topmost else HWND_NOTOPMOST
	_user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)


def place_window_behind(win_to_place: QWidget, behind_win: QWidget):
	if _user32 is None or win_to_place is None or behind_win is None:
		return
	hwnd_place = int(win_to_place.winId())
	hwnd_behind = int(behind_win.winId())
	# Insert win_to_place directly after behind_win in Z order (still in topmost band)
	_user32.SetWindowPos(hwnd_place, hwnd_behind, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)

# Reduce Chromium/Qt log noise and optionally bypass SSL issues (adjust as needed)
if "QTWEBENGINE_CHROMIUM_FLAGS" not in os.environ:
	os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--ignore-certificate-errors --disable-quic --log-level=3"
if "QT_LOGGING_RULES" not in os.environ:
	os.environ["QT_LOGGING_RULES"] = "qt.webengine.*=false;qt.*.debug=false"

try:
	from PySide6.QtWebEngineWidgets import QWebEngineView
	from PySide6.QtWebEngineCore import QWebEnginePage
	WEB_ENGINE_AVAILABLE = True
except Exception:
	WEB_ENGINE_AVAILABLE = False


COMMON_BROWSERS = {
	"Microsoft Edge": r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
	"Google Chrome": r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
	"Google Chrome (x86)": r"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
	"Firefox": r"C:\\Program Files\\Mozilla Firefox\\firefox.exe",
	"Firefox (x86)": r"C:\\Program Files (x86)\\Mozilla Firefox\\firefox.exe",
	"Opera": r"C:\\Users\\%USERNAME%\\AppData\\Local\\Programs\\Opera\\launcher.exe",
}


class CustomWebPage(QWebEnginePage):
	def certificateError(self, certificateError):  # type: ignore[override]
		# Ignore certificate errors to avoid handshake failures in scenarios with self-signed/old TLS
		return True

	def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):  # type: ignore[override]
		from PySide6.QtWebEngineCore import QWebEnginePage as _QWP
		if level == _QWP.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
			_suppress = (
				"Permissions policy violation: accelerometer",
			)
			for key in _suppress:
				if key in message:
					return
			print(f"JS ERROR [{sourceID}:{lineNumber}]: {message}")
		return


class EmbeddedBrowserWindow(QMainWindow):
	def __init__(self, controller: QWidget, url: str, width: int, height: int, opacity: float):
		super().__init__(None)  # no parent to avoid stacking side-effects
		self._controller = controller
		self.setWindowTitle("嵌套浏览器")
		self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
		self.resize(width, height)
		self.setWindowOpacity(opacity)

		if not WEB_ENGINE_AVAILABLE:
			central = QWidget(self)
			self.setCentralWidget(central)
			layout = QVBoxLayout(central)
			label = QLabel("未安装 Qt WebEngine。请在本机安装 PySide6 的 WebEngine 模块。", self)
			label.setWordWrap(True)
			layout.addWidget(label)
			return

		self.web = QWebEngineView(self)
		self.web.setPage(CustomWebPage(self.web))
		self.setCentralWidget(self.web)
		if url:
			self.web.setUrl(QUrl(url))

	def update_opacity(self, value: float):
		self.setWindowOpacity(value)

	def _enforce_order(self):
		# controller must be topmost; place embedded right behind it
		set_window_topmost(self, True)
		set_window_topmost(self._controller, True)
		place_window_behind(self, self._controller)

	def showEvent(self, event):
		super().showEvent(event)
		self._enforce_order()
		self._controller.raise_()
		self._controller.activateWindow()

	def focusInEvent(self, event):
		super().focusInEvent(event)
		self._enforce_order()
		self._controller.raise_()
		self._controller.activateWindow()


class ControlWindow(QWidget):
	def __init__(self):
		super().__init__()
		self.setWindowTitle("浏览器置顶工具")
		self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
		# Ensure control window is topmost at creation
		self.showEvent = self._wrap_show_event(self.showEvent)

		# Widgets
		self.browser_select = QComboBox(self)
		self.browser_select.addItem("选择常见浏览器…", "")
		for name, path in COMMON_BROWSERS.items():
			self.browser_select.addItem(name, path)

		self.custom_path_edit = QLineEdit(self)
		self.custom_path_edit.setPlaceholderText("或手动指定浏览器可执行文件路径…")
		self.browse_btn = QPushButton("浏览…", self)

		self.width_spin = QSpinBox(self)
		self.width_spin.setRange(200, 10000)
		self.width_spin.setValue(1200)
		self.height_spin = QSpinBox(self)
		self.height_spin.setRange(200, 10000)
		self.height_spin.setValue(800)

		self.opacity_spin = QDoubleSpinBox(self)
		self.opacity_spin.setRange(0.1, 1.0)
		self.opacity_spin.setSingleStep(0.05)
		self.opacity_spin.setValue(0.95)
		self.opacity_slider = QSlider(Qt.Horizontal, self)
		self.opacity_slider.setRange(10, 100)
		self.opacity_slider.setSingleStep(5)
		self.opacity_slider.setPageStep(5)
		self.opacity_slider.setValue(int(self.opacity_spin.value() * 100))

		self.url_edit = QLineEdit(self)
		self.url_edit.setPlaceholderText("输入要打开的网址，例如 https://www.example.com")

		self.open_btn = QPushButton("打开浏览器", self)
		self.close_btn = QPushButton("关闭浏览器", self)

		# Group: 浏览器
		browser_group = QGroupBox("浏览器设置", self)
		browser_grid = QGridLayout()
		browser_grid.addWidget(QLabel("常见浏览器"), 0, 0)
		browser_grid.addWidget(self.browser_select, 0, 1)
		browser_grid.addWidget(QLabel("自定义路径"), 1, 0)
		custom_path_row = QHBoxLayout()
		custom_path_row.addWidget(self.custom_path_edit)
		custom_path_row.addWidget(self.browse_btn)
		custom_path_w = QWidget()
		custom_path_w.setLayout(custom_path_row)
		browser_grid.addWidget(custom_path_w, 1, 1)
		browser_grid.setColumnStretch(0, 0)
		browser_grid.setColumnStretch(1, 1)
		browser_group.setLayout(browser_grid)

		# Group: 窗口
		window_group = QGroupBox("窗口设置", self)
		window_form = QFormLayout()
		window_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
		window_form.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
		window_form.setHorizontalSpacing(6)
		window_form.setContentsMargins(6, 6, 6, 6)
		window_form.addRow(QLabel("宽"), self.width_spin)
		window_form.addRow(QLabel("高"), self.height_spin)
		opacity_row_w = QWidget()
		opacity_row = QHBoxLayout(opacity_row_w)
		opacity_row.setContentsMargins(0, 0, 0, 0)
		opacity_row.setSpacing(6)
		opacity_row.addWidget(self.opacity_slider, 1)
		opacity_row.addWidget(self.opacity_spin, 0)
		window_form.addRow(QLabel("透明度"), opacity_row_w)
		window_group.setLayout(window_form)

		# Group: 目标网站
		url_group = QGroupBox("目标网站", self)
		url_grid = QGridLayout()
		url_grid.addWidget(QLabel("网站 URL"), 0, 0)
		url_grid.addWidget(self.url_edit, 0, 1)
		url_grid.setColumnStretch(0, 0)
		url_grid.setColumnStretch(1, 1)
		url_group.setLayout(url_grid)

		# Buttons row
		btn_row = QHBoxLayout()
		btn_row.addItem(QSpacerItem(10, 10, QSizePolicy.Expanding, QSizePolicy.Minimum))
		btn_row.addWidget(self.open_btn)
		btn_row.addWidget(self.close_btn)

		# Root layout
		root = QVBoxLayout(self)
		root.setContentsMargins(12, 12, 12, 12)
		root.setSpacing(10)
		root.addWidget(browser_group)
		root.addWidget(window_group)
		root.addWidget(url_group)
		root.addLayout(btn_row)
		self.setLayout(root)

		# Connections
		self.browse_btn.clicked.connect(self._choose_browser_path)
		self.open_btn.clicked.connect(self._open_browser)
		self.close_btn.clicked.connect(self._close_browser)
		self.opacity_slider.valueChanged.connect(self._on_opacity_slider_changed)
		self.opacity_spin.valueChanged.disconnect()
		self.opacity_spin.valueChanged.connect(self._on_opacity_spin_changed)

		# State
		self.embedded_window = None

	def _wrap_show_event(self, original):
		def _wrapped(event):
			original(event)
			set_window_topmost(self, True)
			self.raise_()
			self.activateWindow()
		return _wrapped

	def _choose_browser_path(self):
		file_path, _ = QFileDialog.getOpenFileName(self, "选择浏览器可执行文件", os.path.expanduser("~"), "可执行文件 (*.exe)")
		if file_path:
			self.custom_path_edit.setText(file_path)

	def _resolve_browser_path(self) -> str:
		path = self.browser_select.currentData() or ""
		custom = self.custom_path_edit.text().strip()
		if custom:
			path = custom
		path = os.path.expandvars(path)
		return path

	def _sync_opacity_if_open(self, value: float):
		if self.embedded_window is not None:
			self.embedded_window.update_opacity(float(value))

	def _on_opacity_slider_changed(self, int_value: int):
		value = max(10, min(100, int_value)) / 100.0
		if abs(self.opacity_spin.value() - value) > 1e-6:
			self.opacity_spin.blockSignals(True)
			self.opacity_spin.setValue(value)
			self.opacity_spin.blockSignals(False)
		self._sync_opacity_if_open(value)

	def _on_opacity_spin_changed(self, value: float):
		iv = int(round(max(0.1, min(1.0, float(value))) * 100))
		if self.opacity_slider.value() != iv:
			self.opacity_slider.blockSignals(True)
			self.opacity_slider.setValue(iv)
			self.opacity_slider.blockSignals(False)
		self._sync_opacity_if_open(float(value))

	def _open_browser(self):
		url_text = self.url_edit.text().strip()
		if not url_text:
			QMessageBox.warning(self, "提示", "请先输入要打开的网址")
			return

		# Validate selected common browser installation when no custom path is provided
		selected_common_path = self.browser_select.currentData() or ""
		custom = self.custom_path_edit.text().strip()
		if selected_common_path and not custom:
			candidate = os.path.expandvars(selected_common_path)
			if not os.path.exists(candidate):
				QMessageBox.warning(self, "未安装指定浏览器", f"未检测到已安装的 {self.browser_select.currentText()}\n期望路径: {candidate}")
				return

		width = self.width_spin.value()
		height = self.height_spin.value()
		opacity = float(self.opacity_spin.value())

		# Create embedded browser window
		self.embedded_window = EmbeddedBrowserWindow(self, url_text, width, height, opacity)
		self.embedded_window.show()
		# Enforce order immediately
		set_window_topmost(self, True)
		set_window_topmost(self.embedded_window, True)
		place_window_behind(self.embedded_window, self)
		self.raise_()
		self.activateWindow()

		# 同步透明度在 valueChanged 中已处理；不再自动启动原生浏览器
		# 如需恢复外部浏览器启动，可在此处调用 subprocess.Popen([...])

	def _close_browser(self):
		if self.embedded_window is not None:
			self.embedded_window.close()
			self.embedded_window = None


def main():
	app = QApplication(sys.argv)
	win = ControlWindow()
	win.resize(QSize(560, 300))
	win.show()
	sys.exit(app.exec())


if __name__ == "__main__":
	main()
