LOGIN_MODE_EMPLOYEE_NO = "employee_no_password"
LOGIN_MODE_LABEL = "工号 + 密码"


def get_h5_login_config() -> dict:
    return {
        "login_mode": LOGIN_MODE_EMPLOYEE_NO,
        "login_mode_label": LOGIN_MODE_LABEL,
        "fields": ["employee_no", "password"],
    }
