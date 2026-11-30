// SPDX-License-Identifier: GPL-2.0
/*
 * Aegis-Q eBPF/XDP Kernel Token Filter.
 * Drops invalid or spoofed tactical frames at the Network Interface Card (NIC) layer in <1µs.
 * Protects the user-space Aegis-Q daemon from DDoS, amplification, and zero-day memory exploits.
 */

#include <linux/bpf.h>
#include <linux/if_ether.h>
#include <linux/ip.h>
#include <linux/udp.h>
#include <bpf/bpf_helpers.h>

#define TACTICAL_UDP_PORT 8088
#define XDP_TOKEN_LEN 16

/* Pinned eBPF BPF_MAP_TYPE_ARRAY holding active 128-bit rotating session token */
struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __type(key, __u32);
    __type(value, __u8[XDP_TOKEN_LEN]);
    __uint(max_entries, 1);
} xdp_token_map SEC(".maps");

SEC("xdp")
int aegis_xdp_packet_filter(struct xdp_md *ctx) {
    void *data_end = (void *)(long)ctx->data_end;
    void *data = (void *)(long)ctx->data;

    /* 1. Parse Ethernet Header */
    struct ethhdr *eth = data;
    if ((void *)(eth + 1) > data_end)
        return XDP_PASS;

    if (eth->h_proto != __constant_htons(ETH_P_IP))
        return XDP_PASS;

    /* 2. Parse IPv4 Header */
    struct iphdr *ip = (void *)(eth + 1);
    if ((void *)(ip + 1) > data_end)
        return XDP_PASS;

    if (ip->protocol != IPPROTO_UDP)
        return XDP_PASS;

    /* 3. Parse UDP Header */
    struct udphdr *udp = (void *)((void *)ip + (ip->ihl * 4));
    if ((void *)(udp + 1) > data_end)
        return XDP_PASS;

    if (udp->dest != __constant_htons(TACTICAL_UDP_PORT))
        return XDP_PASS;

    /* 4. Validate Fast Cryptographic Hardware Token in Payload Header */
    __u8 *payload = (void *)(udp + 1);
    if ((void *)(payload + XDP_TOKEN_LEN) > data_end)
        return XDP_DROP; // Packet truncated or malformed

    __u32 key = 0;
    __u8 *active_token = bpf_map_lookup_elem(&xdp_token_map, &key);
    if (!active_token)
        return XDP_DROP;

    /* Constant-time token verification */
    int diff = 0;
    #pragma unroll
    for (int i = 0; i < XDP_TOKEN_LEN; i++) {
        diff |= payload[i] ^ active_token[i];
    }

    if (diff != 0) {
        /* Drop unauthenticated packet in <1 microsecond before kernel IP stack */
        return XDP_DROP;
    }

    /* Validated: pass directly to Aegis-Q engine */
    return XDP_PASS;
}

char _license[] SEC("license") = "GPL";
