# =============================================================================
# buildozer.spec - Android Packaging Configuration (v1.2.1)
# Designed and programmed by Mr.T
# =============================================================================

[app]

# (str) Title of your application
title = GitSync Cloud Studio

# (str) Package name
package.name = gitsync

# (str) Package domain (needed for android/ios packaging)
package.domain = org.mrt

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf

# (list) Source files to exclude (let empty to not exclude anything)
source.exclude_exts = spec

# (list) List of directory to exclude (let empty to not exclude anything)
source.exclude_dirs = tests, bin, .git, .github, __pycache__

# (str) Application versioning
version = 1.2.1

# (list) Application requirements
requirements = python3,kivy,openssl,requests,certifi,urllib3,charset-normalizer,idna,android,pyjnius

# (str) Presplash of the application
presplash.filename = %(source.dir)s/assets/icon.png

# (str) Icon of the application
icon.filename = %(source.dir)s/assets/icon.png

# (list) Supported orientations
orientation = portrait

#
# OSX Specific
#

# author = Mr.T

osx.python_version = 3
osx.kivy_version = 2.3.0

#
# Android specific
#

fullscreen = 0

# (string) Presplash background color matching app dark theme
android.presplash_color = #0D1117

# (list) Permissions
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE

# (int) Target Android API
android.api = 33

# (int) Minimum API your APK / AAB will support
android.minapi = 21

# (str) Android NDK version to use
android.ndk = 25b

# (int) Android NDK API to use
android.ndk_api = 21

# (bool) Skip trying to update the Android sdk
android.skip_update = False

# (bool) Automatically accept SDK license agreements in CI
android.accept_sdk_license = True

# (str) Android logcat filters to use
android.logcat_filters = *:S python:D

# (list) The Android archs to build for (64-bit + 32-bit compatibility)
android.archs = arm64-v8a, armeabi-v7a

# (bool) enables Android auto backup feature
android.allow_backup = True

#
# Python for android (p4a) specific
#

# (str) python-for-android branch pinned for Python 3.11 compatibility
p4a.branch = release-2024.01.21


[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
