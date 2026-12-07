import os
from dotenv import load_dotenv

load_dotenv()

# Yahan aapki saari values direct daal di gayi hain
BOT_TOKEN = "9246281586:AAFFy06Y2PtHJOYic8YDla0XWinSNA4kYE4"
BOT_API_ID = 32633380
BOT_API_HASH = "187846505603199eadadebd5d631710a"
ADMIN_ID = 8211125995

REPORT_REASONS = {
    "spam":      ("🚫 Spam",            "InputReportReasonSpam"),
    "violence":  ("⚠️ Violence",        "InputReportReasonViolence"),
    "child":     ("👶 Child Abuse",      "InputReportReasonChildAbuse"),
    "porn":      ("🔞 Pornography",      "InputReportReasonPornography"),
    "drugs":     ("💊 Illegal Drugs",    "InputReportReasonIllegalDrugs"),
    "personal":  ("🆔 Personal Details", "InputReportReasonPersonalDetails"),
    "copyright": ("©️ Copyright",        "InputReportReasonCopyright"),
    "fake":      ("🎭 Fake Account",     "InputReportReasonFake"),
}
