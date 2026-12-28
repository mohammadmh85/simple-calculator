"""ماشین‌حساب گرافیکی ساده با PyQt6 و ارزیابی امن عبارت‌های ریاضی."""

import ast
import math
import operator
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


# نگاشت عملگرهای قابل‌نمایش در رابط به عملگرهای ریاضی پایتون
عملگرها = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def محاسبه_گره(گره):
    """فقط گره‌های عددی و عملگرهای چهارگانه را به‌صورت بازگشتی محاسبه می‌کند."""
    if isinstance(گره, ast.Expression):
        return محاسبه_گره(گره.body)

    # پذیرفتن عددهای صحیح و اعشاری، اما رد کردن مقادیر بولی و انواع دیگر
    if isinstance(گره, ast.Constant) and type(گره.value) in (int, float):
        return گره.value

    # محاسبهٔ عملگرهای دودویی مانند جمع و تقسیم
    if isinstance(گره, ast.BinOp) and type(گره.op) in عملگرها:
        راست = محاسبه_گره(گره.right)
        چپ = محاسبه_گره(گره.left)
        if isinstance(گره.op, ast.Div) and راست == 0:
            raise ZeroDivisionError("تقسیم بر صفر مجاز نیست.")
        نتیجه = عملگرها[type(گره.op)](چپ, راست)
        if not math.isfinite(نتیجه):
            raise ValueError("نتیجه خارج از محدودهٔ قابل نمایش است.")
        return نتیجه

    # پشتیبانی از علامت مثبت و منفی پیش از عدد یا عبارت داخل پرانتز
    if isinstance(گره, ast.UnaryOp) and type(گره.op) in عملگرها:
        نتیجه = عملگرها[type(گره.op)](محاسبه_گره(گره.operand))
        if not math.isfinite(نتیجه):
            raise ValueError("نتیجه خارج از محدودهٔ قابل نمایش است.")
        return نتیجه

    # هر ساختار دیگری، از جمله نام متغیر یا فراخوانی تابع، رد می‌شود
    raise ValueError("عبارت شامل ساختار غیرمجاز است.")


def ارزیابی_امن(عبارت):
    """ورودی را محدود می‌کند و با AST، بدون eval، نتیجه را به دست می‌آورد."""
    if not عبارت.strip():
        raise ValueError("ابتدا یک عبارت وارد کنید.")

    # نمادهای نمایشی ماشین‌حساب را به عملگرهای استاندارد تبدیل می‌کنیم
    عبارت_استاندارد = عبارت.replace("×", "*").replace("÷", "/").replace("−", "-")
    نویسه_های_مجاز = set("0123456789.+-*/() \t")
    if any(نویسه not in نویسه_های_مجاز for نویسه in عبارت_استاندارد):
        raise ValueError("عبارت دارای نویسهٔ غیرمجاز است.")

    # تجزیه‌گر فقط برای ساخت درخت نحوی استفاده می‌شود؛ هیچ کدی اجرا نمی‌شود
    درخت = ast.parse(عبارت_استاندارد, mode="eval")
    return محاسبه_گره(درخت)


class ماشین_حساب(QMainWindow):
    """پنجرهٔ اصلی، نمایشگر، دکمه‌ها و دریافت ورودی صفحه‌کلید."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ماشین‌حساب ساده")
        self.setMinimumSize(320, 420)

        # ویجت مرکزی و چیدمان عمودی برای نمایشگر و صفحه‌کلید دکمه‌ها
        مرکزی = QWidget()
        چیدمان_اصلی = QVBoxLayout(مرکزی)
        چیدمان_اصلی.setContentsMargins(14, 14, 14, 14)
        چیدمان_اصلی.setSpacing(12)

        # نمایشگر فقط‌خواندنی است تا ورودی با دکمه‌ها و کلیدهای کیبورد مدیریت شود
        self.نمایشگر = QLineEdit()
        self.نمایشگر.setReadOnly(True)
        self.نمایشگر.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.نمایشگر.setMinimumHeight(64)
        self.نمایشگر.setFont(QFont("Sans Serif", 22))
        self.نمایشگر.setPlaceholderText("۰")
        self.نمایشگر.setAccessibleName("نمایشگر ماشین‌حساب")
        چیدمان_اصلی.addWidget(self.نمایشگر)

        # چیدمان شبکه‌ای دکمه‌ها با QGridLayout
        شبکه = QGridLayout()
        شبکه.setSpacing(8)
        چیدمان_اصلی.addLayout(شبکه)
        خانه_ها = [
            ("C", 0, 0), ("(", 0, 1), (")", 0, 2), ("⌫", 0, 3),
            ("7", 1, 0), ("8", 1, 1), ("9", 1, 2), ("÷", 1, 3),
            ("4", 2, 0), ("5", 2, 1), ("6", 2, 2), ("×", 2, 3),
            ("1", 3, 0), ("2", 3, 1), ("3", 3, 2), ("−", 3, 3),
            ("0", 4, 0), (".", 4, 1), ("=", 4, 2), ("+", 4, 3),
        ]

        # هر دکمه به یک خانه از شبکه وصل می‌شود و ظاهر خوانایی دارد
        for برچسب, سطر, ستون in خانه_ها:
            دکمه = QPushButton(برچسب)
            دکمه.setMinimumSize(58, 58)
            دکمه.setFont(QFont("Sans Serif", 17))
            دکمه.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            شبکه.addWidget(دکمه, سطر, ستون)
            دکمه.clicked.connect(lambda checked=False, مقدار=برچسب: self.پردازش_دکمه(مقدار))

        self.setCentralWidget(مرکزی)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def پردازش_دکمه(self, مقدار):
        """عمل دکمهٔ پاک‌کردن، حذف، مساوی یا افزودن نویسه را انجام می‌دهد."""
        if مقدار == "C":
            self.نمایشگر.clear()
        elif مقدار == "⌫":
            self.نمایشگر.setText(self.نمایشگر.text()[:-1])
        elif مقدار == "=":
            self.حساب_کن()
        else:
            self.نمایشگر.setText(self.نمایشگر.text() + مقدار)
        self.setFocus()

    def حساب_کن(self):
        """عبارت را محاسبه می‌کند و خطاها را با پیام مناسب نمایش می‌دهد."""
        try:
            نتیجه = ارزیابی_امن(self.نمایشگر.text())
            # قالب عدد اعشاری را تا جای ممکن کوتاه و خوانا می‌کنیم
            متن_نتیجه = f"{نتیجه:.12g}" if isinstance(نتیجه, float) else str(نتیجه)
            self.نمایشگر.setText(متن_نتیجه)
        except ZeroDivisionError as خطا:
            QMessageBox.warning(self, "خطای محاسبه", str(خطا))
        except (SyntaxError, ValueError, OverflowError) as خطا:
            پیام = str(خطا) or "لطفاً عبارت ریاضی معتبر وارد کنید."
            QMessageBox.warning(self, "عبارت نامعتبر", پیام)

    def keyPressEvent(self, رویداد):
        """کلیدهای عددی، عملگرها، Enter، پاک‌کردن و Backspace را می‌پذیرد."""
        کلید = رویداد.key()
        متن = رویداد.text()

        # Enter و مساوی محاسبه می‌کنند؛ Backspace آخرین نویسه را پاک می‌کند
        if کلید in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Equal):
            self.حساب_کن()
        elif کلید == Qt.Key.Key_Backspace:
            self.پردازش_دکمه("⌫")
        elif کلید == Qt.Key.Key_Escape or کلید == Qt.Key.Key_Delete:
            self.پردازش_دکمه("C")
        elif متن in "0123456789.+-*/()":
            نگاشت = {"*": "×", "/": "÷", "-": "−"}
            self.پردازش_دکمه(نگاشت.get(متن, متن))
        else:
            # کلیدهای دیگر برای پردازش عادی پنجره باقی می‌مانند
            super().keyPressEvent(رویداد)


# اجرای برنامهٔ Qt و نمایش پنجرهٔ ماشین‌حساب
def main():
    برنامه = QApplication(sys.argv)
    پنجره = ماشین_حساب()
    پنجره.show()
    sys.exit(برنامه.exec())


if __name__ == "__main__":
    main()
