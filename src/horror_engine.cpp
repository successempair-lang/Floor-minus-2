#include <cairo/cairo.h>
#include <librsvg/rsvg.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

static constexpr int W = 480;
static constexpr int H = 854;
static constexpr int FPS = 24;
static constexpr double PI = 3.14159265358979323846;

inline double clampd(double v, double lo, double hi) { return std::max(lo, std::min(hi, v)); }
inline double lerpd(double a, double b, double t) { return a + (b - a) * clampd(t, 0.0, 1.0); }
inline double smoothstep(double e0, double e1, double x) {
    double t = clampd((x - e0) / (e1 - e0), 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}

// ============================================================================
// 1. WAV READER (Extracts exact duration + per-frame RMS for real lip-sync)
// ============================================================================
struct AudioEnvelope {
    double durationSec = 60.0;
    std::vector<double> frameRms;
};

AudioEnvelope analyzeWav(const std::string& path) {
    AudioEnvelope env;
    std::ifstream f(path, std::ios::binary);
    if (!f) {
        std::cerr << "WARN: Could not open " << path << ", defaulting to 55s\n";
        env.durationSec = 55.0;
        env.frameRms.assign(55 * FPS, 0.0);
        return env;
    }
    auto readU32 = [&]() -> uint32_t {
        uint8_t b[4]{};
        f.read(reinterpret_cast<char*>(b), 4);
        return uint32_t(b[0]) | (uint32_t(b[1]) << 8) | (uint32_t(b[2]) << 16) | (uint32_t(b[3]) << 24);
    };
    auto readU16 = [&]() -> uint16_t {
        uint8_t b[2]{};
        f.read(reinterpret_cast<char*>(b), 2);
        return uint16_t(b[0]) | (uint16_t(b[1]) << 8);
    };

    char riff[4]; f.read(riff, 4);
    readU32();
    char wave[4]; f.read(wave, 4);

    uint16_t channels = 1, bitsPerSample = 16;
    uint32_t sampleRate = 24000;
    std::vector<int16_t> samples;

    while (f && !f.eof()) {
        char id[4]{};
        f.read(id, 4);
        if (!f) break;
        uint32_t sz = readU32();
        std::string cid(id, 4);
        if (cid == "fmt ") {
            readU16(); // audioFormat
            channels = readU16();
            sampleRate = readU32();
            readU32(); // byteRate
            readU16(); // blockAlign
            bitsPerSample = readU16();
            if (sz > 16) f.seekg(sz - 16, std::ios::cur);
        } else if (cid == "data") {
            size_t count = sz / 2;
            samples.resize(count);
            f.read(reinterpret_cast<char*>(samples.data()), sz);
            break;
        } else {
            f.seekg(sz + (sz & 1), std::ios::cur);
        }
    }

    size_t totalFramesAudio = samples.size() / std::max<uint16_t>(1, channels);
    env.durationSec = std::max(1.0, double(totalFramesAudio) / double(sampleRate));
    int numVideoFrames = int(std::ceil(env.durationSec * FPS));
    env.frameRms.assign(numVideoFrames, 0.0);

    size_t spf = std::max<size_t>(1, sampleRate / FPS);
    for (int fi = 0; fi < numVideoFrames; ++fi) {
        size_t start = size_t(fi) * spf * channels;
        size_t end = std::min(samples.size(), start + spf * channels);
        double sumSq = 0.0;
        size_t n = 0;
        for (size_t i = start; i < end; i += channels) {
            double s = double(samples[i]) / 32768.0;
            sumSq += s * s;
            ++n;
        }
        double rms = n ? std::sqrt(sumSq / n) : 0.0;
        env.frameRms[fi] = clampd(rms * 4.5, 0.0, 1.0);
    }
    return env;
}

// ============================================================================
// 2. LAYERED PROCEDURAL HORROR SFX GENERATOR (48kHz Stereo WAV)
// ============================================================================
void generateHorrorSfxWav(const std::string& outPath, int part, double durSec) {
    const int sr = 48000;
    const size_t total = size_t(durSec * sr);
    std::vector<double> L(total, 0.0), R(total, 0.0);

    uint32_t seed = 0x1337BEEF ^ (part * 7919);
    auto randf = [&]() -> double {
        seed = seed * 1664525u + 1013904223u;
        return (double(seed & 0xFFFFFF) / double(0x800000)) - 1.0;
    };

    // Base freezing corridor / sub-room tone (filtered brown noise + 50Hz tube hum)
    double bL = 0.0, bR = 0.0;
    for (size_t i = 0; i < total; ++i) {
        double t = double(i) / sr;
        bL = 0.992 * bL + 0.008 * randf();
        bR = 0.992 * bR + 0.008 * randf();
        double wind = 0.22 * (0.65 + 0.35 * std::sin(2 * PI * 0.14 * t));
        double hum = 0.025 * std::sin(2 * PI * 50.0 * t) + 0.012 * std::sin(2 * PI * 100.0 * t);
        L[i] += bL * wind + hum;
        R[i] += bR * wind + hum;
    }

    auto addBellDing = [&](double t0, double amp) {
        size_t s0 = size_t(t0 * sr);
        const double freqs[4] = {1046.5, 2093.0, 2810.0, 3951.0};
        const double amps[4]  = {1.0,    0.55,   0.35,   0.18};
        const double dec[4]   = {1.6,    2.4,    3.8,    5.2};
        for (size_t i = s0; i < std::min(total, s0 + size_t(2.5 * sr)); ++i) {
            double dt = double(i - s0) / sr;
            double v = 0.0;
            for (int k = 0; k < 4; ++k) v += amps[k] * std::exp(-dec[k] * dt) * std::sin(2 * PI * freqs[k] * dt);
            double env = 1.0 - std::exp(-400.0 * dt);
            L[i] += amp * env * v * 0.28;
            R[i] += amp * env * v * 0.28;
        }
    };

    auto addHeartbeat = [&](double t0, double amp) {
        auto beat = [&](double bt, double ba) {
            size_t s0 = size_t(bt * sr);
            for (size_t i = s0; i < std::min(total, s0 + size_t(0.45 * sr)); ++i) {
                double dt = double(i - s0) / sr;
                double f = 58.0 * std::exp(-3.2 * dt) + 28.0;
                double v = std::sin(2 * PI * f * dt) * std::exp(-7.5 * dt);
                L[i] += ba * v;
                R[i] += ba * v;
            }
        };
        beat(t0, amp);
        beat(t0 + 0.24, amp * 0.65);
    };

    auto addImpact = [&](double t0, double amp, double dur) {
        size_t s0 = size_t(t0 * sr);
        double lp = 0.0;
        for (size_t i = s0; i < std::min(total, s0 + size_t(dur * sr)); ++i) {
            double dt = double(i - s0) / sr;
            lp = 0.92 * lp + 0.08 * randf();
            double sub = std::sin(2 * PI * (65.0 * std::exp(-5.0 * dt) + 24.0) * dt);
            double env = std::exp(-4.5 * dt);
            double v = amp * env * (0.65 * sub + 0.75 * lp);
            L[i] += v; R[i] += v;
        }
    };

    auto addStaticBurst = [&](double t0, double dur, double amp) {
        size_t s0 = size_t(t0 * sr);
        for (size_t i = s0; i < std::min(total, s0 + size_t(dur * sr)); ++i) {
            double v = randf() * amp;
            L[i] += v; R[i] += v * 0.9;
        }
    };

    // Part-specific horror cues synced to narrative fractions
    if (part == 1) {
        addBellDing(durSec * 0.16, 0.75);
        addImpact(durSec * 0.15, 0.45, 0.8);
        for (double t = durSec * 0.52; t < durSec * 0.96; t += 0.92) addHeartbeat(t, 0.36);
        addImpact(durSec * 0.95, 0.70, 1.4);
    } else if (part == 2) {
        for (double t = durSec * 0.22; t < durSec * 0.65; t += 0.78) addHeartbeat(t, 0.32);
        addImpact(durSec * 0.26, 0.35, 0.35);
        addImpact(durSec * 0.32, 0.35, 0.35);
        addImpact(durSec * 0.66, 0.75, 0.9);
        addBellDing(durSec * 0.74, 0.45);
        addImpact(durSec * 0.94, 0.65, 1.2);
    } else if (part == 3) {
        for (double t = durSec * 0.04; t < durSec * 0.24; t += 0.34) addImpact(t, 0.22, 0.15);
        for (double t = durSec * 0.46; t < durSec * 0.92; t += 0.85) addHeartbeat(t, 0.35);
        addStaticBurst(durSec * 0.84, 0.38, 0.32);
        addImpact(durSec * 0.91, 0.68, 1.1);
    } else {
        addImpact(durSec * 0.04, 0.35, 0.8);
        for (double t = durSec * 0.38; t < durSec * 0.94; t += 0.88) addHeartbeat(t, 0.38);
        addBellDing(durSec * 0.62, 0.68);
        addStaticBurst(durSec * 0.93, 0.25, 0.35);
        addImpact(durSec * 0.94, 0.82, 1.5);
    }

    // Write 16-bit stereo WAV
    std::ofstream out(outPath, std::ios::binary);
    uint32_t dataBytes = uint32_t(total * 4);
    auto w32 = [&](uint32_t v) { out.write(reinterpret_cast<const char*>(&v), 4); };
    auto w16 = [&](uint16_t v) { out.write(reinterpret_cast<const char*>(&v), 2); };
    out.write("RIFF", 4); w32(36 + dataBytes); out.write("WAVE", 4);
    out.write("fmt ", 4); w32(16); w16(1); w16(2); w32(sr); w32(sr * 4); w16(4); w16(16);
    out.write("data", 4); w32(dataBytes);
    for (size_t i = 0; i < total; ++i) {
        int16_t sl = int16_t(clampd(L[i], -0.98, 0.98) * 32767.0);
        int16_t sr_s = int16_t(clampd(R[i], -0.98, 0.98) * 32767.0);
        w16(uint16_t(sl)); w16(uint16_t(sr_s));
    }
}

// ============================================================================
// 3. 2-BONE ANALYTICAL IK SOLVER & PUPPET RIG STATE
// ============================================================================
struct Vec2 { double x = 0, y = 0; };
struct IKResult { double a1Deg = 0, a2Deg = 0; };

IKResult solveTwoBoneIK(Vec2 root, Vec2 target, double len1, double len2, bool bendRight) {
    double dx = target.x - root.x, dy = target.y - root.y;
    double dist = clampd(std::hypot(dx, dy), std::abs(len1 - len2) + 1.0, len1 + len2 - 0.5);
    double baseAng = std::atan2(dy, dx);
    double cosA = clampd((len1 * len1 + dist * dist - len2 * len2) / (2.0 * len1 * dist), -1.0, 1.0);
    double cosB = clampd((len1 * len1 + len2 * len2 - dist * dist) / (2.0 * len1 * len2), -1.0, 1.0);
    double a1 = baseAng + (bendRight ? -std::acos(cosA) : std::acos(cosA));
    double bend = PI - std::acos(cosB);
    double a2 = bendRight ? bend : -bend;
    return {a1 * 180.0 / PI - 90.0, a2 * 180.0 / PI};
}

struct PuppetRig {
    double x = 240, y = 520, scale = 1.0;
    double torsoTilt = 0.0, breath = 0.0;
    double neckAngle = 0.0, headTilt = 0.0;
    double lArmUpper = 14.0, lArmLower = -10.0;
    double rArmUpper = -14.0, rArmLower = 10.0;
    double lLegUpper = 4.0, lLegLower = 0.0;
    double rLegUpper = -4.0, rLegLower = 0.0;
    double gazeX = 0.0, gazeY = 0.0;
    double blink = 0.0;      // 0 open -> 1 closed
    double fear = 0.0;       // 0 neutral -> 1 terror
    double smile = 0.0;      // 0 neutral -> 1 creepy grin
    double mouthOpen = 0.0;  // lip-sync driven [0..1]
    double leftEyeWhite = 0.0;  // 0 brown -> 1 solid white
    double rightEyeWhite = 0.0; // 0 brown -> 1 solid white
    bool isWatchman = false;
    bool holdingPhone = false;
    std::string phoneText = "";
};

// ============================================================================
// 4. SEPARATED SVG 2D PUPPET BUILDER (Overlapping joint caps = zero gaps)
// ============================================================================
void emitCharacterSVG(std::ostringstream& s, const PuppetRig& r, const std::string& idPrefix) {
    const std::string ink = "#0c0c0c";
    const std::string skin = r.isWatchman ? "#bfa692" : "#c99f7e";
    const std::string skinSh = r.isWatchman ? "#967d6a" : "#9c7356";
    const std::string jacket = r.isWatchman ? "#49535c" : "#25292e";
    const std::string jacketSh = r.isWatchman ? "#323940" : "#16191d";
    const std::string shirt = r.isWatchman ? "#6a746c" : "#495246";
    const std::string pants = "#1e2126";

    double eyeScaleY = std::max(0.06, 1.0 - r.blink);
    double browLift = -r.fear * 5.5;
    double browTilt = r.fear * 14.0 - r.smile * 6.0;
    double pupilR = lerpd(4.2, 2.3, r.fear);
    double mouthH = 2.0 + r.mouthOpen * 16.0 + r.fear * 5.0;

    s << "<g id='" << idPrefix << "_root' transform='translate(" << r.x << "," << (r.y + r.breath)
      << ") scale(" << r.scale << ")'>\n";

    // --- LEGS (Hip -> Thigh -> Knee Cap -> Shin -> Boot) ---
    auto emitLeg = [&](const std::string& side, double hipX, double uAng, double lAng) {
        s << "<g id='" << idPrefix << "_thigh_" << side << "' transform='translate(" << hipX << ",76) rotate(" << uAng << ")'>\n"
          << "  <circle cx='0' cy='0' r='22' fill='" << pants << "' stroke='" << ink << "' stroke-width='3'/>\n"
          << "  <path d='M-21,0 L21,0 L17,92 C17,104 -17,104 -17,92 Z' fill='" << pants << "' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "  <rect x='-18' y='34' width='12' height='24' rx='3' fill='#171a1f' stroke='" << ink << "' stroke-width='2'/>\n"
          << "  <g id='" << idPrefix << "_shin_" << side << "' transform='translate(0,90) rotate(" << lAng << ")'>\n"
          << "    <circle cx='0' cy='0' r='16' fill='" << pants << "' stroke='" << ink << "' stroke-width='2.8'/>\n"
          << "    <path d='M-16,0 L16,0 L13,88 L-13,88 Z' fill='" << pants << "' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "    <path d='M-15,84 L16,84 L24,108 L-18,108 Z' fill='#141518' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "  </g>\n</g>\n";
    };
    emitLeg("l", -24, r.lLegUpper, r.lLegLower);
    emitLeg("r",  24, r.rLegUpper, r.rLegLower);

    // --- TORSO + HOODIE / UNIFORM ---
    s << "<g id='" << idPrefix << "_torso' transform='rotate(" << r.torsoTilt << ")'>\n"
      << "  <path d='M-52,-68 Q0,-86 52,-68 L44,82 Q0,92 -44,82 Z' fill='" << jacket << "' stroke='" << ink << "' stroke-width='3.5'/>\n"
      << "  <path d='M-22,-72 L22,-72 L15,78 L-15,78 Z' fill='" << shirt << "' stroke='" << ink << "' stroke-width='2.5'/>\n"
      << "  <path d='M-50,-66 Q-26,-52 -16,78 L-44,80 Z' fill='" << jacketSh << "' opacity='0.55'/>\n"
      << "  <path d='M-28,-74 Q0,-56 28,-74' fill='none' stroke='" << ink << "' stroke-width='3.5'/>\n";

    // --- ARMS (Shoulder Cap -> Upper Arm -> Elbow Cap -> Forearm -> Hand) ---
    auto emitArm = [&](const std::string& side, double shX, double uAng, double lAng, bool phone) {
        s << "  <g id='" << idPrefix << "_arm_upper_" << side << "' transform='translate(" << shX << ",-54) rotate(" << uAng << ")'>\n"
          << "    <circle cx='0' cy='0' r='19' fill='" << jacket << "' stroke='" << ink << "' stroke-width='3'/>\n"
          << "    <path d='M-17,0 L17,0 L14,74 C14,86 -14,86 -14,74 Z' fill='" << jacket << "' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "    <g id='" << idPrefix << "_forearm_" << side << "' transform='translate(0,72) rotate(" << lAng << ")'>\n"
          << "      <circle cx='0' cy='0' r='14' fill='" << jacket << "' stroke='" << ink << "' stroke-width='2.6'/>\n"
          << "      <path d='M-14,0 L14,0 L11,66 L-11,66 Z' fill='" << jacket << "' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "      <ellipse cx='0' cy='76' rx='11' ry='14' fill='" << skin << "' stroke='" << ink << "' stroke-width='2.8'/>\n";
        if (phone) {
            s << "      <rect x='-18' y='52' width='36' height='58' rx='5' fill='#0e141c' stroke='#5588aa' stroke-width='2.2'/>\n"
              << "      <rect x='-15' y='56' width='30' height='48' rx='2' fill='#9ee0ff' opacity='0.9'/>\n"
              << "      <text x='0' y='82' font-family='sans-serif' font-size='8' font-weight='bold' fill='#0a1218' text-anchor='middle'>"
              << r.phoneText << "</text>\n";
        }
        s << "    </g>\n  </g>\n";
    };
    emitArm("l", -52, r.lArmUpper, r.lArmLower, false);
    emitArm("r",  52, r.rArmUpper, r.rArmLower, r.holdingPhone);

    // --- NECK & HEAD SUB-RIG ---
    s << "  <g id='" << idPrefix << "_neck' transform='translate(0,-74) rotate(" << r.neckAngle << ")'>\n"
      << "    <path d='M-16,8 L-14,-24 L14,-24 L16,8 Z' fill='" << skinSh << "' stroke='" << ink << "' stroke-width='3'/>\n"
      << "    <g id='" << idPrefix << "_head' transform='translate(0,-22) rotate(" << r.headTilt << ")'>\n"
      << "      <ellipse cx='-36' cy='-36' rx='7' ry='12' fill='" << skinSh << "' stroke='" << ink << "' stroke-width='2.8'/>\n"
      << "      <ellipse cx='36' cy='-36' rx='7' ry='12' fill='" << skinSh << "' stroke='" << ink << "' stroke-width='2.8'/>\n"
      << "      <path d='M-36,-48 C-38,-88 38,-88 36,-48 C35,-16 20,2 0,4 C-20,2 -35,-16 -36,-48 Z' fill='" << skin << "' stroke='" << ink << "' stroke-width='3.4'/>\n"
      << "      <path d='M-32,-18 Q0,4 32,-18 Q22,2 0,4 Q-22,2 -32,-18 Z' fill='#3b302a' opacity='0.32'/>\n"; // subtle stubble

    // Dark under-eye circles
    s << "      <path d='M-24,-34 Q-15,-28 -6,-34' fill='none' stroke='#3d2b24' stroke-width='2.5' opacity='0.7'/>\n"
      << "      <path d='M6,-34 Q15,-28 24,-34' fill='none' stroke='#3d2b24' stroke-width='2.5' opacity='0.7'/>\n";

    // EYES (Left & Right independent white-eye fade + gaze tracking + blink)
    auto emitEye = [&](const std::string& side, double ex, double whiteAmt) {
        s << "      <g id='" << idPrefix << "_eye_" << side << "' transform='translate(" << ex << ",-42) scale(1," << eyeScaleY << ")'>\n"
          << "        <ellipse cx='0' cy='0' rx='10.5' ry='6.8' fill='#eef2f5' stroke='" << ink << "' stroke-width='2.4'/>\n";
        double irisAlpha = 1.0 - clampd(whiteAmt, 0.0, 1.0);
        if (irisAlpha > 0.02) {
            s << "        <g opacity='" << irisAlpha << "'>\n"
              << "          <circle cx='" << (r.gazeX * 3.8) << "' cy='" << (r.gazeY * 2.2) << "' r='" << (pupilR + 1.6) << "' fill='#2b1d14'/>\n"
              << "          <circle cx='" << (r.gazeX * 3.8) << "' cy='" << (r.gazeY * 2.2) << "' r='" << pupilR << "' fill='#070707'/>\n"
              << "          <circle cx='" << (r.gazeX * 3.8 - 1.4) << "' cy='" << (r.gazeY * 2.2 - 1.4) << "' r='1.1' fill='#ffffff'/>\n"
              << "        </g>\n";
        }
        if (whiteAmt > 0.2) {
            s << "        <ellipse cx='0' cy='0' rx='10' ry='6.4' fill='#ffffff' opacity='" << (whiteAmt * 0.65) << "'/>\n";
        }
        s << "      </g>\n";
    };
    emitEye("l", -15.5, r.leftEyeWhite);
    emitEye("r",  15.5, r.rightEyeWhite);

    // EYEBROWS
    s << "      <path d='M-27," << (-54 + browLift) << " Q-15," << (-58 + browLift - browTilt * 0.2) << " -5," << (-52 + browLift + browTilt * 0.25)
      << "' fill='none' stroke='" << ink << "' stroke-width='3.6' stroke-linecap='round'/>\n"
      << "      <path d='M5," << (-52 + browLift + browTilt * 0.25) << " Q15," << (-58 + browLift - browTilt * 0.2) << " 27," << (-54 + browLift)
      << "' fill='none' stroke='" << ink << "' stroke-width='3.6' stroke-linecap='round'/>\n";

    // NOSE
    s << "      <path d='M0,-42 L-3,-25 L4,-23' fill='none' stroke='" << ink << "' stroke-width='2.2' stroke-linecap='round'/>\n";

    // MOUTH (Lip-sync + Fear/Creepy Smile)
    if (r.smile > 0.35) {
        s << "      <path d='M-17,-14 Q0," << (-4 + r.smile * 10.0) << " 17,-14 Q0," << (-10 + r.smile * 4.0) << " -17,-14 Z' fill='#e6e8e0' stroke='" << ink << "' stroke-width='2.4'/>\n";
    } else {
        s << "      <ellipse cx='0' cy='-12' rx='" << (9.0 + r.mouthOpen * 4.5) << "' ry='" << (mouthH * 0.5)
          << "' fill='#2a0c0e' stroke='" << ink << "' stroke-width='2.4'/>\n";
        if (mouthH > 6.5) {
            s << "      <rect x='-7' y='" << (-12 - mouthH * 0.42) << "' width='14' height='3.5' rx='1' fill='#e8e6dc'/>\n";
        }
    }

    // HAIR / WATCHMAN CAP
    if (r.isWatchman) {
        s << "      <path d='M-38,-62 Q0,-98 38,-62 L44,-54 Q0,-64 -44,-54 Z' fill='#202830' stroke='" << ink << "' stroke-width='3.2'/>\n"
          << "      <rect x='-10' y='-74' width='20' height='8' rx='2' fill='#8a7b4a' stroke='" << ink << "' stroke-width='1.8'/>\n";
    } else {
        s << "      <path d='M-39,-48 C-44,-82 -18,-98 4,-96 C28,-96 44,-80 39,-46 C34,-62 24,-70 12,-66 C2,-76 -12,-72 -22,-64 C-28,-68 -35,-60 -39,-48 Z' fill='#111317' stroke='" << ink << "' stroke-width='3'/>\n"
          << "      <path d='M-22,-76 L-12,-58 M-4,-82 L2,-62 M16,-78 L24,-60' stroke='#2b313a' stroke-width='2.2' stroke-linecap='round'/>\n";
    }
    s << "    </g>\n  </g>\n</g>\n</g>\n";
}

// ============================================================================
// 5. SUBTITLE TRACKS PER PART (Synced to exact narrative timestamps)
// ============================================================================
struct SubLine { double t0, t1; std::string text; };

std::vector<SubLine> getSubtitles(int part, double D) {
    if (part == 1) return {
        {0.0, D*0.14, "Meri building mein sirf ek basement hai (-1)..."},
        {D*0.14, D*0.26, "Par raat 1:17 baje lift FLOOR -2 par ruk gayi."},
        {D*0.26, D*0.44, "Andar se freezer jaisi thandi hawa aur safed corridor..."},
        {D*0.44, D*0.56, "\"Galti se aa gaye beta... upar chale jao.\""},
        {D*0.56, D*0.74, "Uski dono aankhon mein putliyan hi nahi thi!"},
        {D*0.74, D*0.92, "Register mein mera signature: 01:22 AM..."},
        {D*0.92, D,      "Par phone mein abhi sirf 01:18 baje the."}
    };
    if (part == 2) return {
        {0.0, D*0.18, "Maine ghabra kar CLOSE button peetna shuru kiya..."},
        {D*0.18, D*0.32, "\"01:22 ho gaye beta... unhe pata chal gaya.\""},
        {D*0.32, D*0.54, "Mere hi padosi safed aankhon ke saath daud rahe the..."},
        {D*0.54, D*0.68, "Par unke kadmon ki EK BHI AAWAZ nahi aa rahi thi!"},
        {D*0.68, D*0.84, "Aakhiri second mein darwaza band hua..."},
        {D*0.84, D,      "Chaabi par likha tha: FLAT 402 — ASLI VIKRAM."}
    };
    if (part == 3) return {
        {0.0, D*0.22, "Main seedhiyon se bhaag kar Flat 402 pahuncha..."},
        {D*0.22, D*0.44, "Andar dining table par MAIN KHUD chai pee raha tha!"},
        {D*0.44, D*0.66, "Usne gardan ghumayi... aur phone baja: 'Main Khud'"},
        {D*0.66, D*0.84, "\"Floor -2 par sirf wo log rehte hain jo...\""},
        {D*0.84, D,      "Call cut gaya... aur darwaza andar se khulne laga."}
    };
    return {
        {0.0, D*0.22, "Darwaza khula... par pura flat khaali aur thanda tha."},
        {D*0.22, D*0.44, "Table par garam chai... aur Floor -2 ka register!"},
        {D*0.44, D*0.66, "Aaine mein dekha: meri left aankh ki putli GAYAB thi."},
        {D*0.66, D*0.86, "Rule 2: 24 ghante mein tumhari jagah koi aur le lega."},
        {D*0.86, D,      "TIME LEFT: 23:58:00 — NEXT STOP: FLOOR -3"}
    };
}

// ============================================================================
// 6. SCENE COMPOSITOR (Generates full cinematic 480x854 SVG per frame)
// ============================================================================
std::string buildFrameSVG(int part, int frameIdx, double t, double D, double rms) {
    double p = clampd(t / D, 0.0, 1.0);
    std::ostringstream s;
    s << std::fixed << std::setprecision(2);
    s << "<svg xmlns='http://www.w3.org/2000/svg' width='" << W << "' height='" << H << "' viewBox='0 0 " << W << " " << H << "'>\n";

    // Flickering horror light & handheld camera shake
    double flicker = (std::sin(t * 37.0) * std::sin(t * 13.7) > 0.72) ? 0.42 : 1.0;
    double tremor = (part == 2 && p > 0.30 && p < 0.78) ? 4.5 : (p > 0.55 ? 1.8 : 0.7);
    double camX = std::sin(t * 21.3) * tremor;
    double camY = std::cos(t * 17.9) * tremor;
    double camZoom = 1.0 + 0.08 * smoothstep(0.0, 1.0, p);

    s << "<defs>\n"
      << "  <radialGradient id='vig' cx='50%' cy='48%' r='68%'>\n"
      << "    <stop offset='40%' stop-color='#000000' stop-opacity='0'/>\n"
      << "    <stop offset='100%' stop-color='#020408' stop-opacity='0.88'/>\n"
      << "  </radialGradient>\n"
      << "  <linearGradient id='corrBg' x1='0' y1='0' x2='0' y2='1'>\n"
      << "    <stop offset='0%' stop-color='#0b131c'/>\n"
      << "    <stop offset='50%' stop-color='#1a2936'/>\n"
      << "    <stop offset='100%' stop-color='#080c12'/>\n"
      << "  </linearGradient>\n"
      << "</defs>\n";

    s << "<rect width='" << W << "' height='" << H << "' fill='#070a0f'/>\n";
    s << "<g transform='translate(" << (W/2.0 + camX) << "," << (H/2.0 + camY) << ") scale(" << camZoom << ") translate(" << (-W/2.0) << "," << (-H/2.0) << ")'>\n";

    // Base blinking pattern
    double blinkCycle = std::fmod(t, 4.2);
    double blink = (blinkCycle > 4.02) ? std::sin((blinkCycle - 4.02) / 0.18 * PI) : 0.0;

    PuppetRig vikram;
    vikram.breath = std::sin(t * 2.8) * 2.6;
    vikram.blink = blink;
    vikram.mouthOpen = rms;

    // ------------------------------------------------------------------------
    // PART 1: Lift opens to Floor -2, Watchman white eyes, 01:22 AM Register
    // ------------------------------------------------------------------------
    if (part == 1) {
        s << "<rect width='" << W << "' height='" << H << "' fill='url(#corrBg)'/>\n";
        // Perspective corridor walls + flickering fluorescent tubes
        s << "<polygon points='0,0 160,210 160,610 0,854' fill='#101a24' stroke='#06090d' stroke-width='3'/>\n"
          << "<polygon points='480,0 320,210 320,610 480,854' fill='#101a24' stroke='#06090d' stroke-width='3'/>\n"
          << "<rect x='160' y='210' width='160' height='400' fill='#060b10'/>\n";
        for (int k = 0; k < 4; ++k) {
            double yT = 40 + k * 48;
            double wT = 220 - k * 42;
            s << "<rect x='" << (240 - wT/2) << "' y='" << yT << "' width='" << wT << "' height='" << (14 - k*2)
              << "' fill='#d9f4ff' opacity='" << (0.85 * flicker) << "'/>\n";
        }

        // Watchman at desk in background
        if (p > 0.18 && p < 0.78) {
            PuppetRig wm;
            wm.isWatchman = true;
            wm.x = 318; wm.y = 445; wm.scale = 0.56;
            wm.headTilt = lerpd(18.0, 0.0, smoothstep(0.46, 0.56, p));
            wm.leftEyeWhite = 1.0; wm.rightEyeWhite = 1.0;
            wm.smile = smoothstep(0.52, 0.65, p);
            wm.mouthOpen = (p > 0.36 && p < 0.52) ? rms : 0.0;
            emitCharacterSVG(s, wm, "watchman");
            s << "<rect x='232' y='485' width='175' height='92' fill='#38261a' stroke='#0c0c0c' stroke-width='3'/>\n"
              << "<rect x='280' y='476' width='74' height='14' fill='#e6dec8' stroke='#0c0c0c' stroke-width='2'/>\n";
        }

        // Foreground Lift Frame + LED "-2"
        double doorOpen = smoothstep(0.14, 0.24, p);
        s << "<rect x='0' y='0' width='" << (240 - doorOpen * 200) << "' height='" << H << "' fill='#2a3038' stroke='#0c0c0c' stroke-width='4'/>\n"
          << "<rect x='" << (240 + doorOpen * 200) << "' y='0' width='240' height='" << H << "' fill='#2a3038' stroke='#0c0c0c' stroke-width='4'/>\n"
          << "<rect x='172' y='34' width='136' height='46' rx='6' fill='#0c0f14' stroke='#404954' stroke-width='3'/>\n"
          << "<text x='240' y='67' font-family='monospace' font-size='32' font-weight='bold' fill='#ff2a2a' text-anchor='middle'>"
          << (p < 0.12 ? "-1" : "-2") << "</text>\n";

        // Vikram foreground
        vikram.x = 152; vikram.y = 565; vikram.scale = 1.38;
        vikram.fear = smoothstep(0.48, 0.62, p);
        vikram.gazeX = 0.65;
        emitCharacterSVG(s, vikram, "vikram");

        // Close-up Insert: Register 01:22 AM vs Phone 01:18 AM
        if (p >= 0.76) {
            double a = smoothstep(0.76, 0.81, p);
            s << "<g opacity='" << a << "'>\n"
              << "  <rect x='36' y='210' width='408' height='310' rx='8' fill='#dfd5be' stroke='#1a140e' stroke-width='5'/>\n"
              << "  <text x='240' y='262' font-family='serif' font-size='22' font-weight='bold' fill='#1a140e' text-anchor='middle'>FLOOR -2 LOGBOOK</text>\n"
              << "  <line x1='60' y1='282' x2='420' y2='282' stroke='#443' stroke-width='2'/>\n"
              << "  <text x='70' y='335' font-family='monospace' font-size='21' fill='#181818'>NAME: VIKRAM (402)</text>\n"
              << "  <text x='70' y='385' font-family='monospace' font-size='24' font-weight='bold' fill='#a60d0d'>ENTRY: 01:22 AM</text>\n"
              << "  <text x='70' y='440' font-family='serif' font-style='italic' font-size='28' fill='#10244a'>Signed: Vikram</text>\n"
              << "  <rect x='130' y='545' width='220' height='64' rx='10' fill='#0c141d' stroke='#4d8ab5' stroke-width='3'/>\n"
              << "  <text x='240' y='586' font-family='monospace' font-size='26' fill='#a3e4ff' text-anchor='middle'>PHONE: 01:18 AM</text>\n"
              << "</g>\n";
        }
    }
    // ------------------------------------------------------------------------
    // PART 2: Silent running neighbors + Pale hand in door + Flat 402 Key
    // ------------------------------------------------------------------------
    else if (part == 2) {
        s << "<rect width='" << W << "' height='" << H << "' fill='url(#corrBg)'/>\n";
        // Sequential lights shutting off
        for (int k = 0; k < 4; ++k) {
            bool on = p < (0.28 + k * 0.11);
            if (on) {
                double yT = 60 + k * 52, wT = 200 - k * 36;
                s << "<rect x='" << (240 - wT/2) << "' y='" << yT << "' width='" << wT << "' height='12' fill='#cfefff' opacity='" << (0.8 * flicker) << "'/>\n";
            }
        }
        // Sprinting white-eyed neighbors growing larger down corridor
        if (p > 0.25 && p < 0.76) {
            double runT = smoothstep(0.25, 0.72, p);
            for (int n = 0; n < 3; ++n) {
                PuppetRig nb;
                nb.isWatchman = (n == 1);
                nb.x = 220 + (n - 1) * (46 + runT * 42);
                nb.y = lerpd(430, 560, runT) + std::abs(std::sin(t * 14.0 + n)) * -18.0;
                nb.scale = lerpd(0.32, 0.92, runT);
                nb.leftEyeWhite = 1.0; nb.rightEyeWhite = 1.0; nb.smile = 1.0;
                nb.lLegUpper = std::sin(t * 14.0 + n) * 32.0;
                nb.rLegUpper = -std::sin(t * 14.0 + n) * 32.0;
                nb.lArmUpper = -std::sin(t * 14.0 + n) * 38.0;
                nb.rArmUpper = std::sin(t * 14.0 + n) * 38.0;
                emitCharacterSVG(s, nb, "neighbor_" + std::to_string(n));
            }
        }
        // Closing lift doors + Pale Hand wedged in gap
        double closeAmt = smoothstep(0.05, 0.76, p);
        if (p > 0.54 && p < 0.70) closeAmt = 0.68; // jammed by hand!
        double gap = lerpd(175, 0, closeAmt);
        s << "<rect x='0' y='0' width='" << (240 - gap) << "' height='" << H << "' fill='#262c34' stroke='#0c0c0c' stroke-width='4'/>\n"
          << "<rect x='" << (240 + gap) << "' y='0' width='240' height='" << H << "' fill='#262c34' stroke='#0c0c0c' stroke-width='4'/>\n";
        if (p > 0.53 && p < 0.71) {
            double hx = 240 + gap - 18;
            s << "<g transform='translate(" << hx << ",470)'>\n"
              << "  <path d='M40,-20 L0,-28 L-28,-16 L-4,-8 L-32,2 L-4,8 L-28,20 L6,20 L40,14 Z' fill='#cad3d8' stroke='#0c0c0c' stroke-width='3'/>\n"
              << "</g>\n";
        }
        // Vikram smashing close button using 2-bone IK!
        vikram.x = 135; vikram.y = 580; vikram.scale = 1.35;
        vikram.fear = 1.0;
        IKResult ik = solveTwoBoneIK({-52, -54}, {-95, -20 + std::sin(t * 28.0) * 14.0}, 72, 66, false);
        vikram.lArmUpper = ik.a1Deg; vikram.lArmLower = ik.a2Deg;
        vikram.rArmUpper = (p > 0.62 && p < 0.72) ? -75.0 : -22.0;
        emitCharacterSVG(s, vikram, "vikram");

        // Key Tag Insert: FLAT 402 — ASLI VIKRAM
        if (p >= 0.80) {
            double a = smoothstep(0.80, 0.85, p);
            s << "<g opacity='" << a << "'>\n"
              << "  <rect x='46' y='280' width='388' height='210' rx='12' fill='#14181f' stroke='#666' stroke-width='4'/>\n"
              << "  <circle cx='120' cy='385' r='32' fill='none' stroke='#a89878' stroke-width='9'/>\n"
              << "  <rect x='150' y='378' width='88' height='14' fill='#a89878'/>\n"
              << "  <rect x='220' y='330' width='190' height='110' rx='6' fill='#e6d8a8' stroke='#222' stroke-width='3'/>\n"
              << "  <text x='315' y='374' font-family='monospace' font-size='22' font-weight='bold' fill='#111' text-anchor='middle'>FLAT 402</text>\n"
              << "  <text x='315' y='412' font-family='monospace' font-size='20' font-weight='bold' fill='#a60d0d' text-anchor='middle'>ASLI VIKRAM</text>\n"
              << "</g>\n";
        }
    }
    // ------------------------------------------------------------------------
    // PART 3: Flat 402 Window -> Doppelganger Vikram + Phone "Main Khud"
    // ------------------------------------------------------------------------
    else if (part == 3) {
        s << "<rect width='" << W << "' height='" << H << "' fill='#0a1019'/>\n";
        // Apartment hallway wall + Door "402"
        s << "<rect x='24' y='110' width='180' height='580' fill='#241b16' stroke='#0c0c0c' stroke-width='4'/>\n"
          << "<text x='114' y='230' font-family='serif' font-size='44' font-weight='bold' fill='#b89e68' text-anchor='middle'>402</text>\n";
        // Warm living room window on right showing Doppelganger Vikram
        s << "<rect x='226' y='170' width='228' height='360' fill='#382515' stroke='#0c0c0c' stroke-width='5'/>\n";
        PuppetRig dop;
        dop.x = 344; dop.y = 435; dop.scale = 0.85;
        dop.headTilt = lerpd(-18.0, 4.0, smoothstep(0.42, 0.56, p));
        dop.smile = smoothstep(0.48, 0.62, p);
        dop.gazeX = -0.7;
        dop.leftEyeWhite = smoothstep(0.70, 0.90, p) * 0.5;
        emitCharacterSVG(s, dop, "doppelganger");
        // Tea cup + window frame
        s << "<rect x='280' y='460' width='140' height='68' fill='#4a301e' stroke='#0c0c0c' stroke-width='3'/>\n"
          << "<rect x='304' y='438' width='28' height='22' rx='4' fill='#dedad0' stroke='#0c0c0c' stroke-width='2'/>\n"
          << "<line x1='226' y1='350' x2='454' y2='350' stroke='#0c0c0c' stroke-width='6'/>\n";

        // Outside Vikram holding phone "Main Khud"
        vikram.x = 148; vikram.y = 580; vikram.scale = 1.32;
        vikram.fear = smoothstep(0.24, 0.45, p);
        vikram.gazeX = 0.8;
        vikram.holdingPhone = (p > 0.50);
        vikram.phoneText = "Main Khud";
        IKResult phoneIK = solveTwoBoneIK({52, -54}, {10, 5}, 72, 66, true);
        if (vikram.holdingPhone) { vikram.rArmUpper = phoneIK.a1Deg; vikram.rArmLower = phoneIK.a2Deg; }
        emitCharacterSVG(s, vikram, "vikram");
    }
    // ------------------------------------------------------------------------
    // PART 4: Mirror Solid-White Left Eye Reveal + Floor -3 Countdown
    // ------------------------------------------------------------------------
    else {
        s << "<rect width='" << W << "' height='" << H << "' fill='#0b1318'/>\n";
        // Bathroom tiles + Fogged Mirror
        s << "<rect x='44' y='92' width='392' height='460' rx='6' fill='#1c2a33' stroke='#526573' stroke-width='7'/>\n";
        // Mirror Reflection Vikram (Left eye turns solid white; right eye fades at end!)
        PuppetRig ref = vikram;
        ref.x = 240; ref.y = 435; ref.scale = 1.48;
        ref.fear = smoothstep(0.36, 0.54, p);
        ref.leftEyeWhite = smoothstep(0.38, 0.46, p);
        ref.rightEyeWhite = smoothstep(0.84, 0.98, p);
        emitCharacterSVG(s, ref, "mirror_vikram");

        // Fog vignette on mirror glass
        s << "<rect x='44' y='92' width='392' height='460' fill='url(#vig)' opacity='0.45'/>\n";
        // Over-the-shoulder foreground silhouette
        s << "<path d='M280,854 Q340,610 480,580 L480,854 Z' fill='#0d1014' stroke='#050608' stroke-width='4'/>\n";

        // Register Rules + Floor -3 Countdown Overlay
        if (p >= 0.66) {
            double a = smoothstep(0.66, 0.72, p);
            s << "<g opacity='" << a << "'>\n"
              << "  <rect x='30' y='520' width='420' height='215' rx='10' fill='#dfd5be' stroke='#1a140e' stroke-width='4'/>\n"
              << "  <text x='240' y='560' font-family='serif' font-size='18' font-weight='bold' fill='#141414' text-anchor='middle'>RULE 1: AANKHON MEIN MAT DEKHNA</text>\n"
              << "  <text x='240' y='592' font-family='serif' font-size='17' font-weight='bold' fill='#141414' text-anchor='middle'>RULE 2: 24 GHANTE MEIN REPLACEMENT</text>\n"
              << "  <line x1='54' y1='614' x2='426' y2='614' stroke='#8a1414' stroke-width='2'/>\n"
              << "  <text x='240' y='656' font-family='monospace' font-size='26' font-weight='bold' fill='#b00d0d' text-anchor='middle'>TIME LEFT: 23:58:00</text>\n"
              << "  <text x='240' y='698' font-family='monospace' font-size='24' font-weight='bold' fill='#111111' text-anchor='middle'>NEXT STOP: FLOOR -3</text>\n"
              << "</g>\n";
        }
    }

    // Floating Atmospheric Fog + Dust Motes
    for (int i = 0; i < 10; ++i) {
        double fx = std::fmod(i * 97.0 + t * (14.0 + i * 2.5), W + 120.0) - 60.0;
        double fy = 120.0 + (i * 73 % 620) + std::sin(t * 1.3 + i) * 14.0;
        s << "<circle cx='" << fx << "' cy='" << fy << "' r='" << (1.8 + (i % 3)) << "' fill='#cfe6f5' opacity='0.24'/>\n";
    }
    s << "</g>\n"; // end camera transform

    // Cinematic Vignette + Clean Subtitles (No HUD clutter)
    s << "<rect width='" << W << "' height='" << H << "' fill='url(#vig)'/>\n";
    for (const auto& sub : getSubtitles(part, D)) {
        if (t >= sub.t0 && t < sub.t1) {
            s << "<text x='240' y='798' font-family='sans-serif' font-size='19' font-weight='bold' fill='#000000' stroke='#000000' stroke-width='5' text-anchor='middle'>"
              << sub.text << "</text>\n"
              << "<text x='240' y='798' font-family='sans-serif' font-size='19' font-weight='bold' fill='#f5f2e8' text-anchor='middle'>"
              << sub.text << "</text>\n";
            break;
        }
    }
    s << "</svg>\n";
    return s.str();
}

// ============================================================================
// 7. MAIN RENDER PIPELINE (C++ -> librsvg/Cairo -> FFmpeg 480p MP4)
// ============================================================================
int main(int argc, char** argv) {
    if (argc < 4) {
        std::cerr << "Usage: ./horror_engine <part 1..4> <input_vo.wav> <output.mp4>\n";
        return 1;
    }
    int part = std::stoi(argv[1]);
    std::string voPath = argv[2];
    std::string outMp4 = argv[3];

    AudioEnvelope env = analyzeWav(voPath);
    std::string sfxPath = "sfx_part" + std::to_string(part) + ".wav";
    std::string rawVid = "raw_part" + std::to_string(part) + ".mp4";

    std::cout << "[Part " << part << "] Duration: " << env.durationSec << "s (" << env.frameRms.size() << " frames)\n";
    generateHorrorSfxWav(sfxPath, part, env.durationSec);

    std::string ffCmd = "ffmpeg -y -f rawvideo -pix_fmt bgra -s " + std::to_string(W) + "x" + std::to_string(H) +
                        " -r " + std::to_string(FPS) + " -i - -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p " + rawVid;
    FILE* pipe = popen(ffCmd.c_str(), "w");
    if (!pipe) { std::cerr << "FFmpeg pipe failed!\n"; return 1; }

    cairo_surface_t* surf = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, W, H);
    cairo_t* cr = cairo_create(surf);
    RsvgRectangle vp{0.0, 0.0, double(W), double(H)};

    int totalFrames = int(env.frameRms.size());
    for (int f = 0; f < totalFrames; ++f) {
        double t = double(f) / FPS;
        std::string svg = buildFrameSVG(part, f, t, env.durationSec, env.frameRms[f]);
        GError* err = nullptr;
        RsvgHandle* handle = rsvg_handle_new_from_data(reinterpret_cast<const guint8*>(svg.data()), svg.size(), &err);
        if (handle) {
            cairo_set_operator(cr, CAIRO_OPERATOR_CLEAR);
            cairo_paint(cr);
            cairo_set_operator(cr, CAIRO_OPERATOR_OVER);
            rsvg_handle_render_document(handle, cr, &vp, &err);
            g_object_unref(handle);
        }
        if (err) { g_error_free(err); }
        cairo_surface_flush(surf);
        fwrite(cairo_image_surface_get_data(surf), 1, size_t(W) * size_t(H) * 4, pipe);
    }

    cairo_destroy(cr);
    cairo_surface_destroy(surf);
    pclose(pipe);

    // Final mux: Video + Consistent Voiceover + Layered Horror SFX (-16 LUFS)
    std::string muxCmd =
        "ffmpeg -y -i " + rawVid + " -i \"" + voPath + "\" -i " + sfxPath +
        " -filter_complex \"[1:a]aresample=48000,volume=1.15[vo];[2:a]volume=0.55[sfx];[vo][sfx]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=11[aout]\" "
        " -map 0:v -map \"[aout]\" -c:v copy -c:a aac -b:a 192k -shortest \"" + outMp4 + "\"";
    int rc = std::system(muxCmd.c_str());
    std::cout << "[Part " << part << "] Done -> " << outMp4 << " (rc=" << rc << ")\n";
    return rc;
}
