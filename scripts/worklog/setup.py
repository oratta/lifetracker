"""
Setup script for py2app to create WorklogCapture.app
"""
from setuptools import setup

APP = ['worklog_capture.py']
OPTIONS = {
    'argv_emulation': False,
    'plist': {
        'CFBundleName': 'WorklogCapture',
        'CFBundleDisplayName': 'Worklog Capture',
        'CFBundleIdentifier': 'com.oratta.worklog-capture',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'LSUIElement': True,  # Hide from Dock
        'NSScreenCaptureUsageDescription': 'Worklog needs screen capture to OCR your work activities.',
        'NSAppleEventsUsageDescription': 'Worklog needs to get active window information.',
    },
    'packages': ['ocrmac'],
}

setup(
    app=APP,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
