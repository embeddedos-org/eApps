// SPDX-License-Identifier: MIT
// eWiFi: a wide 5 GHz network occupies every channel of its block.
#include "eapps_test.h"
// Included to set the scan result and to build in every category configuration.
#include "../../apps/ewifi/ewifi_engine.c"

static int nets_on(int channel) {
    ewifi_channel_t ch[EWIFI_MAX_CHANNELS];
    int n = ewifi_channel_analysis(ch, EWIFI_MAX_CHANNELS);
    for (int i = 0; i < n; i++)
        if (ch[i].band == EWIFI_BAND_5G && ch[i].number == channel) return ch[i].network_count;
    return -1;
}
static void one_network(int channel, int width) {
    memset(g_networks, 0, sizeof(g_networks));
    g_networks[0].band = EWIFI_BAND_5G;
    g_networks[0].channel = channel;
    g_networks[0].width_mhz = width;
    g_network_count = 1;
}

int main(void) {
    TEST_SUITE("eWiFi channel width");
    ewifi_engine_init();
    ASSERT_EQ(ewifi_best_channel(EWIFI_BAND_5G), 165, "built-in scan: 165 is the free channel");
    one_network(36, 80);
    ASSERT_TRUE(nets_on(36) == 1 && nets_on(40) == 1 && nets_on(44) == 1 && nets_on(48) == 1, "80 MHz covers 36-48");
    ASSERT_EQ(nets_on(149), 0, "and nothing in the upper band");
    one_network(157, 40);
    ASSERT_TRUE(nets_on(157) == 1 && nets_on(161) == 1, "40 MHz covers 157 and 161");
    ASSERT_TRUE(nets_on(153) == 0 && nets_on(165) == 0, "but not 153 or 165");
    one_network(44, 20);
    ASSERT_TRUE(nets_on(44) == 1 && nets_on(40) == 0 && nets_on(48) == 0, "20 MHz covers one channel");
    one_network(36, 80);
    for (int i = 1; i < 6; i++) g_networks[i] = g_networks[0];
    g_network_count = 6;
    ewifi_channel_t ch[EWIFI_MAX_CHANNELS];
    int n = ewifi_channel_analysis(ch, EWIFI_MAX_CHANNELS);
    int worst = 0;
    for (int i = 0; i < n; i++) if (ch[i].utilization_pct > worst) worst = ch[i].utilization_pct;
    ASSERT_EQ(worst, 100, "utilization stops at 100");
    TEST_EXIT();
}
