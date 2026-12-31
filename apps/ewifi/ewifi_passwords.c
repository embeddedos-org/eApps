// SPDX-License-Identifier: MIT
// eWiFi Password Extraction — reads saved WiFi credentials from your own OS
//
// Platform commands used:
//   Windows: netsh wlan show profile name="SSID" key=clear
//   Linux:   nmcli -s -g 802-11-wireless.ssid,802-11-wireless-security.psk connection show
//   macOS:   security find-generic-password -D "AirPort network password" -a "SSID" -w
//
// NOTE: Requires appropriate privileges on each platform:
//   Windows: Run as admin for key=clear to reveal passwords
//   Linux:   Root or NetworkManager policy allows access
//   macOS:   User must approve keychain access prompt

#include "ewifi.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#ifdef _WIN32
#include <windows.h>
#define popen  _popen
#define pclose _pclose
#endif

#if defined(__linux__)
/* Map NetworkManager's key-mgmt to the security enum. "wpa-psk" covers WPA and
 * WPA2; WPA2 is assumed. "none" is NetworkManager's name for WEP, and a network
 * without security has no key-mgmt at all. */
static ewifi_security_t security_from_key_mgmt(const char *key_mgmt)
{
    if (strcmp(key_mgmt, "wpa-psk") == 0) return EWIFI_SEC_WPA2_PSK;
    if (strcmp(key_mgmt, "sae") == 0) return EWIFI_SEC_WPA3_SAE;
    if (strcmp(key_mgmt, "wpa-eap") == 0) return EWIFI_SEC_WPA2_ENT;
    if (strcmp(key_mgmt, "wpa-eap-suite-b-192") == 0) return EWIFI_SEC_WPA3_ENT;
    if (strcmp(key_mgmt, "none") == 0 || strcmp(key_mgmt, "ieee8021x") == 0)
        return EWIFI_SEC_WEP;
    return EWIFI_SEC_OPEN;
}
#endif

/* ---- Trim whitespace ---- */
static void trim(char *s)
{
    int len = (int)strlen(s);
    while (len > 0 && (s[len-1] == '\n' || s[len-1] == '\r' || s[len-1] == ' '))
        s[--len] = '\0';
    char *start = s;
    while (*start == ' ') start++;
    if (start != s) memmove(s, start, strlen(start) + 1);
}

/* ================================================================
 *  WINDOWS: netsh wlan show profiles / show profile key=clear
 * ================================================================ */
#ifdef _WIN32

static int extract_profiles_win(ewifi_saved_cred_t *out, int max)
{
    FILE *fp = popen("netsh wlan show profiles", "r");
    if (!fp) return 0;

    char line[256];
    int count = 0;
    while (fgets(line, sizeof(line), fp) && count < max) {
        /* Look for "All User Profile" or "User Profile" lines */
        char *marker = strstr(line, ": ");
        if (!marker) continue;
        if (!strstr(line, "Profile") && !strstr(line, "profile")) continue;

        marker += 2;
        trim(marker);
        if (strlen(marker) == 0) continue;

        memset(&out[count], 0, sizeof(ewifi_saved_cred_t));
        strncpy(out[count].ssid, marker, sizeof(out[count].ssid) - 1);
        out[count].ssid[sizeof(out[count].ssid) - 1] = '\0';
        out[count].password_found = false;
        count++;
    }
    pclose(fp);
    return count;
}

/* ---- Windows profile parsing ------------------------------------------- */

/* Map a netsh "Security"/"Cipher" value to the security enum. Unknown or
 * missing values fall back to OPEN so callers never read garbage. */
static ewifi_security_t ewifi_security_from_str(const char *s)
{
    if (!s || !*s) return EWIFI_SEC_OPEN;
    if (strstr(s, "WPA3")) {
        return (strstr(s, "Enterprise") || strstr(s, "enterprise"))
            ? EWIFI_SEC_WPA3_ENT : EWIFI_SEC_WPA3_SAE;
    }
    if (strstr(s, "WPA2")) {
        return (strstr(s, "Enterprise") || strstr(s, "enterprise"))
            ? EWIFI_SEC_WPA2_ENT : EWIFI_SEC_WPA2_PSK;
    }
    if (strstr(s, "WPA"))  return EWIFI_SEC_WPA;
    if (strstr(s, "WEP"))  return EWIFI_SEC_WEP;
    return EWIFI_SEC_OPEN;
}

static bool extract_key_for_profile_win(const char *ssid, ewifi_saved_cred_t *cred)
{
    char cmd[256];

    /* The profile name originates from netsh output, which in turn reflects
     * SSIDs the machine has seen, so it is not trustworthy input. Fail closed
     * rather than let it reach the command line unchecked. */
    if (!ssid || !ewifi_shell_arg_is_safe_win(ssid)) return false;

    snprintf(cmd, sizeof(cmd),
             "netsh wlan show profile name=\"%s\" key=clear", ssid);

    FILE *fp = popen(cmd, "r");
    if (!fp) return false;

    char line[256];
    bool security_set = false;
    memset(cred, 0, sizeof(*cred));
    strncpy(cred->ssid, ssid, sizeof(cred->ssid) - 1);
    cred->ssid[sizeof(cred->ssid) - 1] = '\0';

    while (fgets(line, sizeof(line), fp)) {
        /* Key Content : password_here */
        if (strstr(line, "Key Content") || strstr(line, "key content") ||
            strstr(line, "Schl") /* German locale */) {
            char *val = strstr(line, ": ");
            if (val) {
                val += 2;
                trim(val);
                strncpy(cred->password, val, sizeof(cred->password) - 1);
                cred->password[sizeof(cred->password) - 1] = '\0';
                cred->password_found = (strlen(cred->password) > 0);
            }
        }
        /* Authentication : WPA2-Personal */
        if (strstr(line, "Authentication") || strstr(line, "authentication")) {
            char *val = strstr(line, ": ");
            if (val) {
                val += 2;
                trim(val);
                strncpy(cred->auth_type, val, sizeof(cred->auth_type) - 1);
                cred->auth_type[sizeof(cred->auth_type) - 1] = '\0';
            }
        }
        /* Cipher / Security -> security enum. */
        if (!security_set &&
            (strstr(line, "Cipher") || strstr(line, "cipher") ||
             strstr(line, "Security") || strstr(line, "security"))) {
            char *val = strstr(line, ": ");
            if (val) {
                val += 2;
                trim(val);
                cred->security = ewifi_security_from_str(val);
                security_set = true;
            }
        }
    }
    pclose(fp);
    return cred->password_found;
}

int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max)
{
    int count = extract_profiles_win(out, max);
    for (int i = 0; i < count; i++) {
        ewifi_saved_cred_t detailed;
        if (extract_key_for_profile_win(out[i].ssid, &detailed)) {
            out[i] = detailed;
        }
    }
    return count;
}

bool ewifi_extract_password_for_ssid(const char *ssid, ewifi_saved_cred_t *out)
{
    return extract_key_for_profile_win(ssid, out);
}

/* ================================================================
 *  LINUX: nmcli connection show
 * ================================================================ */
#elif defined(__linux__)

int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max)
{
    /* nmcli -t -f NAME,TYPE connection show --active */
    FILE *fp = popen("nmcli -t -f NAME,TYPE connection show 2>/dev/null", "r");
    if (!fp) return 0;

    char line[256];
    int count = 0;
    while (fgets(line, sizeof(line), fp) && count < max) {
        trim(line);
        /* Format: SSID:802-11-wireless */
        if (!strstr(line, "wireless")) continue;
        char *colon = strchr(line, ':');
        if (colon) *colon = '\0';

        memset(&out[count], 0, sizeof(ewifi_saved_cred_t));
        strncpy(out[count].ssid, line, EWIFI_SSID_MAX - 1);

        /* A saved profile name is just an SSID the machine once joined, so it
         * is no more trustworthy than a scan result. Quote it before it
         * reaches the shell; skip the entry if it cannot be quoted. */
        char q_ssid[128];
        char cmd[256];
        if (!ewifi_shell_quote_posix(out[count].ssid, q_ssid, sizeof(q_ssid)))
            continue;

        snprintf(cmd, sizeof(cmd),
                 "nmcli -s -g 802-11-wireless-security.psk connection show %s 2>/dev/null",
                 q_ssid);
        FILE *fp2 = popen(cmd, "r");
        if (fp2) {
            char pass[EWIFI_PASS_MAX] = {0};
            if (fgets(pass, sizeof(pass), fp2)) {
                trim(pass);
                if (strlen(pass) > 0) {
                    strncpy(out[count].password, pass, EWIFI_PASS_MAX - 1);
                    out[count].password_found = true;
                }
            }
            pclose(fp2);
        }

        /* Get auth type */
        snprintf(cmd, sizeof(cmd),
                 "nmcli -g 802-11-wireless-security.key-mgmt connection show %s 2>/dev/null",
                 q_ssid);
        FILE *fp3 = popen(cmd, "r");
        if (fp3) {
            char auth[24] = {0};
            if (fgets(auth, sizeof(auth), fp3)) {
                trim(auth);
                strncpy(out[count].auth_type, auth, sizeof(out[count].auth_type) - 1);
                out[count].security = security_from_key_mgmt(auth);
            }
            pclose(fp3);
        }

        count++;
    }
    pclose(fp);
    return count;
}

bool ewifi_extract_password_for_ssid(const char *ssid, ewifi_saved_cred_t *out)
{
    char q_ssid[128];
    char cmd[256];

    if (!ssid || !out) return false;
    memset(out, 0, sizeof(*out));
    strncpy(out->ssid, ssid, EWIFI_SSID_MAX - 1);

    /* ssid is attacker-chosen: it comes from a scan. Quote it. */
    if (!ewifi_shell_quote_posix(ssid, q_ssid, sizeof(q_ssid))) return false;

    snprintf(cmd, sizeof(cmd),
             "nmcli -s -g 802-11-wireless-security.psk connection show %s 2>/dev/null",
             q_ssid);
    FILE *fp = popen(cmd, "r");
    if (!fp) return false;

    char pass[EWIFI_PASS_MAX] = {0};
    if (fgets(pass, sizeof(pass), fp)) {
        trim(pass);
        if (strlen(pass) > 0) {
            strncpy(out->password, pass, EWIFI_PASS_MAX - 1);
            out->password_found = true;
        }
    }
    pclose(fp);
    return out->password_found;
}

/* ================================================================
 *  macOS: security find-generic-password
 * ================================================================ */
#elif defined(__APPLE__)

int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max)
{
    /* List preferred networks via networksetup */
    FILE *fp = popen(
        "networksetup -listpreferredwirelessnetworks en0 2>/dev/null | tail -n +2", "r");
    if (!fp) return 0;

    char line[256];
    int count = 0;
    while (fgets(line, sizeof(line), fp) && count < max) {
        trim(line);
        if (strlen(line) == 0) continue;

        memset(&out[count], 0, sizeof(ewifi_saved_cred_t));
        strncpy(out[count].ssid, line, EWIFI_SSID_MAX - 1);

        /* Try to get password from keychain. A preferred-network name is an
         * SSID the machine once joined, so quote it before it reaches the
         * shell; skip the entry if it cannot be quoted. */
        char q_ssid[128];
        char cmd[256];
        if (!ewifi_shell_quote_posix(out[count].ssid, q_ssid, sizeof(q_ssid)))
            continue;

        snprintf(cmd, sizeof(cmd),
                 "security find-generic-password "
                 "-D \"AirPort network password\" -a %s -w 2>/dev/null",
                 q_ssid);
        FILE *fp2 = popen(cmd, "r");
        if (fp2) {
            char pass[EWIFI_PASS_MAX] = {0};
            if (fgets(pass, sizeof(pass), fp2)) {
                trim(pass);
                if (strlen(pass) > 0 && strstr(pass, "could not be found") == NULL) {
                    strncpy(out[count].password, pass, EWIFI_PASS_MAX - 1);
                    out[count].password_found = true;
                }
            }
            pclose(fp2);
        }

        strncpy(out[count].auth_type, "WPA/WPA2", sizeof(out[count].auth_type) - 1);
        if (out[count].password_found) out[count].security = EWIFI_SEC_WPA2_PSK;
        count++;
    }
    pclose(fp);
    return count;
}

bool ewifi_extract_password_for_ssid(const char *ssid, ewifi_saved_cred_t *out)
{
    char q_ssid[128];
    char cmd[256];

    if (!ssid || !out) return false;
    memset(out, 0, sizeof(*out));
    strncpy(out->ssid, ssid, EWIFI_SSID_MAX - 1);

    /* ssid is attacker-chosen: it comes from a scan. Quote it. */
    if (!ewifi_shell_quote_posix(ssid, q_ssid, sizeof(q_ssid))) return false;

    snprintf(cmd, sizeof(cmd),
             "security find-generic-password "
             "-D \"AirPort network password\" -a %s -w 2>/dev/null",
             q_ssid);
    FILE *fp = popen(cmd, "r");
    if (!fp) return false;

    char pass[EWIFI_PASS_MAX] = {0};
    if (fgets(pass, sizeof(pass), fp)) {
        trim(pass);
        if (strlen(pass) > 0 && strstr(pass, "could not be found") == NULL) {
            strncpy(out->password, pass, EWIFI_PASS_MAX - 1);
            out->password_found = true;
        }
    }
    pclose(fp);
    return out->password_found;
}

/* ================================================================
 *  FALLBACK: Simulated data for embedded / unsupported platforms
 * ================================================================ */
#else

int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max)
{
    if (max < 3) return 0;
    memset(out, 0, 3 * sizeof(ewifi_saved_cred_t));

    strncpy(out[0].ssid, "DEMO_5G_NETWORK", sizeof(out[0].ssid) - 1);
    out[0].ssid[sizeof(out[0].ssid) - 1] = '\0';
    strncpy(out[0].password, "DEMO_PASS_2026", sizeof(out[0].password) - 1);
    out[0].password[sizeof(out[0].password) - 1] = '\0';
    strncpy(out[0].auth_type, "WPA3-SAE", sizeof(out[0].auth_type) - 1);
    out[0].auth_type[sizeof(out[0].auth_type) - 1] = '\0';
    out[0].security = EWIFI_SEC_WPA3_SAE;
    out[0].password_found = true;

    strncpy(out[1].ssid, "SIMULATED_HOME", sizeof(out[1].ssid) - 1);
    out[1].ssid[sizeof(out[1].ssid) - 1] = '\0';
    strncpy(out[1].password, "SIMULATED_123", sizeof(out[1].password) - 1);
    out[1].password[sizeof(out[1].password) - 1] = '\0';
    strncpy(out[1].auth_type, "WPA2-PSK", sizeof(out[1].auth_type) - 1);
    out[1].auth_type[sizeof(out[1].auth_type) - 1] = '\0';
    out[1].security = EWIFI_SEC_WPA2_PSK;
    out[1].password_found = true;

    strncpy(out[2].ssid, "OFFICE_LAB_TEST", sizeof(out[2].ssid) - 1);
    out[2].ssid[sizeof(out[2].ssid) - 1] = '\0';
    strncpy(out[2].auth_type, "WPA2-Enterprise", sizeof(out[2].auth_type) - 1);
    out[2].auth_type[sizeof(out[2].auth_type) - 1] = '\0';
    out[2].security = EWIFI_SEC_WPA2_ENT;
    out[2].password_found = false;

    return 3;
}

bool ewifi_extract_password_for_ssid(const char *ssid, ewifi_saved_cred_t *out)
{
    ewifi_saved_cred_t all[3];
    int count = ewifi_extract_saved_passwords(all, 3);
    for (int i = 0; i < count; i++) {
        if (strcmp(all[i].ssid, ssid) == 0) {
            *out = all[i];
            return out->password_found;
        }
    }
    return false;
}

#endif
