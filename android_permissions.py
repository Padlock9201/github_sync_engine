# =============================================================================
# android_permissions.py - Safe Runtime & All-Files Storage Permission Helper
# Designed and programmed by Mr.T
# =============================================================================

from kivy.utils import platform


def is_android() -> bool:
    """Return True when running on an Android device."""
    return platform == "android"


def has_storage_permission() -> bool:
    """Return True if full file access is granted on the current platform."""
    if not is_android():
        return True

    try:
        from jnius import autoclass

        BuildVersion = autoclass("android.os.Build$VERSION")
        sdk_int = int(BuildVersion.SDK_INT)

        if sdk_int >= 30:
            Environment = autoclass("android.os.Environment")
            return bool(Environment.isExternalStorageManager())

        from android.permissions import Permission, check_permission

        return bool(
            check_permission(Permission.READ_EXTERNAL_STORAGE)
            and check_permission(Permission.WRITE_EXTERNAL_STORAGE)
        )
    except Exception:
        return False


def request_storage_permission() -> bool:
    """Request runtime or Android 11+ All-Files storage permission."""
    if not is_android() or has_storage_permission():
        return True

    try:
        from jnius import autoclass

        BuildVersion = autoclass("android.os.Build$VERSION")
        sdk_int = int(BuildVersion.SDK_INT)

        if sdk_int >= 30:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Settings = autoclass("android.provider.Settings")
            Uri = autoclass("android.net.Uri")

            activity = PythonActivity.mActivity
            package_uri = Uri.parse(f"package:{activity.getPackageName()}")

            try:
                intent = Intent(
                    Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                    package_uri,
                )
                activity.startActivity(intent)
            except Exception:
                fallback_intent = Intent(
                    Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION
                )
                activity.startActivity(fallback_intent)
            return False

        from android.permissions import Permission, request_permissions

        request_permissions(
            [
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ]
        )
        return False
    except Exception:
        return False
