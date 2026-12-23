struct Parameters {
    uv: vec4<f32>,
    // native units per developed white, peak in native units, opacity, mode
    light: vec4<f32>,
    // x >= 0.5: nearest texel (true pixels when magnified); yzw unused
    sampling: vec4<f32>,
};
@group(0) @binding(0) var photograph: texture_2d<f32>;
@group(0) @binding(1) var<uniform> parameters: Parameters;

struct Vertex {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
};
@vertex
fn vertex(@builtin(vertex_index) index: u32) -> Vertex {
    let positions = array<vec2<f32>, 3>(
        vec2<f32>(-1.0, 1.0), vec2<f32>(3.0, 1.0), vec2<f32>(-1.0, -3.0));
    let p = positions[index];
    var out: Vertex;
    out.position = vec4<f32>(p, 0.0, 1.0);
    out.uv = mix(parameters.uv.xy, parameters.uv.zw, vec2<f32>((p.x + 1.0) * 0.5, (1.0 - p.y) * 0.5));
    return out;
}

// RGBA32Float is not universally filterable. Four exact f32 loads provide
// bilinear interpolation without a float16 working texture or optional feature.
fn sample_linear(uv: vec2<f32>) -> vec3<f32> {
    let dimensions = vec2<i32>(textureDimensions(photograph));
    let p = uv * vec2<f32>(dimensions) - 0.5;
    let a = vec2<i32>(floor(p));
    let t = fract(p);
    let end = dimensions - vec2<i32>(1);
    let c00 = textureLoad(photograph, clamp(a, vec2<i32>(0), end), 0).rgb;
    let c10 = textureLoad(photograph, clamp(a + vec2<i32>(1, 0), vec2<i32>(0), end), 0).rgb;
    let c01 = textureLoad(photograph, clamp(a + vec2<i32>(0, 1), vec2<i32>(0), end), 0).rgb;
    let c11 = textureLoad(photograph, clamp(a + vec2<i32>(1, 1), vec2<i32>(0), end), 0).rgb;
    return mix(mix(c00, c10, t.x), mix(c01, c11, t.x), t.y);
}

fn sample_nearest(uv: vec2<f32>) -> vec3<f32> {
    let dimensions = vec2<i32>(textureDimensions(photograph));
    let p = vec2<i32>(floor(uv * vec2<f32>(dimensions)));
    return textureLoad(photograph, clamp(p, vec2<i32>(0), dimensions - vec2<i32>(1)), 0).rgb;
}

fn present(sampled: vec3<f32>, display: vec4<f32>) -> vec4<f32> {
    var light = sampled;
    if display.w >= 1.0 {
        if display.w >= 2.0 {
            light = select(light / 12.92, pow((light + 0.055) / 1.055, vec3<f32>(2.4)), light > vec3<f32>(0.04045));
        }
        let alpha = display.z;
        return vec4<f32>(light * display.x * alpha, alpha);
    }
    light *= display.x;
    // Preserve hue when fitting measured display headroom. Negative components
    // remain representable in scRGB, rather than clipping wide-gamut colors.
    let peak = max(max(light.r, light.g), light.b);
    light *= min(1.0, display.y / max(peak, 0.000001));
    let alpha = display.z;
    return vec4<f32>(light * alpha, alpha);
}

@fragment
fn fragment(in: Vertex) -> @location(0) vec4<f32> {
    var light = sample_linear(in.uv);
    if parameters.sampling.x >= 0.5 {
        light = sample_nearest(in.uv);
    }
    return present(light, parameters.light);
}

// The photograph turned beneath an upright frame (crop and straighten).
struct Turned {
    // texture uv at the rectangle's top left, and its change across it
    across: vec4<f32>,
    // its change down the rectangle; zw unused
    down: vec4<f32>,
    // the texture uv this layer owns, minimum and maximum
    core: vec4<f32>,
    light: vec4<f32>,
    sampling: vec4<f32>,
};
@group(0) @binding(1) var<uniform> turned: Turned;

@vertex
fn vertex_turned(@builtin(vertex_index) index: u32) -> Vertex {
    let positions = array<vec2<f32>, 3>(
        vec2<f32>(-1.0, 1.0), vec2<f32>(3.0, 1.0), vec2<f32>(-1.0, -3.0));
    let p = positions[index];
    let t = vec2<f32>((p.x + 1.0) * 0.5, (1.0 - p.y) * 0.5);
    var out: Vertex;
    out.position = vec4<f32>(p, 0.0, 1.0);
    out.uv = turned.across.xy + t.x * turned.across.zw + t.y * turned.down.xy;
    return out;
}

@fragment
fn fragment_turned(in: Vertex) -> @location(0) vec4<f32> {
    if any(in.uv < turned.core.xy) || any(in.uv > turned.core.zw) {
        discard;
    }
    var light = sample_linear(in.uv);
    if turned.sampling.x >= 0.5 {
        light = sample_nearest(in.uv);
    }
    return present(light, turned.light);
}
