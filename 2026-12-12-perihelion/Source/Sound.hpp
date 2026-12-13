#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
using namespace std;

constexpr int sr = 48000, length = sr * 120;
constexpr float tau = 6.28318530718f, dt = 1.f / sr;
struct Stereo {
    float l = 0, r = 0;
    Stereo operator+(Stereo b) const { return {l + b.l, r + b.r}; }
    Stereo operator*(float f) const { return {l * f, r * f}; }
    void operator+=(Stereo b) {
        l += b.l;
        r += b.r;
    }
};
uint32_t seed = 747;
float randomUnit() {
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return (int32_t)seed * 4.65661287e-10f;
}
float ramp(float x) {
    x = clamp(x, 0.f, 1.f);
    return x * x * (3 - 2 * x);
}
float osc(float p) { return sinf(tau * p); }
float envExp(float t, float rate) { return expf(-t * rate); }
Stereo pan(float p) { return {sqrtf(1 - p), sqrtf(1 + p)}; }
int wrap(int i) { return (i + length) % length; }
