[app]
title = StudyWithMe
package.name = studywithme
package.domain = com.studywithme
source.dir = .
source.include_exts = py,png,jpg,wav,txt
source.include_patterns = assets/*,veriler/*,../asistan_mantik.py,../veri_kayit.py
version = 1.0
requirements = python3,kivy,numpy

orientation = portrait
osx.python_version = 3
osx.kivy_version = 2.3.0

android.minapi    = 26
android.api       = 33
android.archs     = arm64-v8a, armeabi-v7a
android.permissions = CAMERA, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE

[buildozer]
log_level = 2
warn_on_root = 1
