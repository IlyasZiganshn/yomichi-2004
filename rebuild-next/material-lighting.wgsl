// Independent scalar lighting core for the WebGPU candidate renderer.
// Units match lighting-reference.mjs. No renderer or GPU compilation claimed.
const PI: f32 = 3.141592653589793;
fn fresnel_schlick(f0: vec3f, vh: f32) -> vec3f {
    return f0 + (vec3f(1.0) - f0) * pow(1.0 - clamp(vh, 0.0, 1.0), 5.0);
}
fn pbr_brdf(base_color: vec3f, metallic: f32, roughness: f32, n: vec3f, v: vec3f, l: vec3f, dielectric_f0: f32) -> vec3f {
    // Contract: n/v/l are nonzero unit vectors. All material colors are linear.
    let nv = dot(n, v);
    let nl = dot(n, l);
    if (nv <= 0.0 || nl <= 0.0) { return vec3f(0.0); }
    let sum_vl = v + l;
    if (dot(sum_vl, sum_vl) < 1e-12) { return vec3f(0.0); }
    let h = normalize(sum_vl);
    let nh = clamp(dot(n, h), 0.0, 1.0);
    let vh = clamp(dot(v, h), 0.0, 1.0);
    let metal = clamp(metallic, 0.0, 1.0);
    let r = clamp(roughness, 0.045, 1.0);
    let a = r * r;
    let a2 = a * a;
    let d = (1.0 - nh * nh) + a2 * nh * nh;
    let D = a2 / (PI * d * d);
    let vis = 0.5 / max(1e-10, nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2));
    let f0 = mix(vec3f(clamp(dielectric_f0, 0.0, 1.0)), clamp(base_color, vec3f(0.0), vec3f(1.0)), metal);
    let F = fresnel_schlick(f0, vh);
    return (vec3f(1.0) - F) * (1.0 - metal) * clamp(base_color, vec3f(0.0), vec3f(1.0)) / PI + D * vis * F;
}
fn indirect_radiance(base_color: vec3f, metallic: f32, dielectric_f0: f32, probe_e: vec3f,
    measured_e: vec3f, measured_coverage: f32, material_ao: f32, specular_l: vec3f, specular_visibility: f32) -> vec3f {
    let metal = clamp(metallic, 0.0, 1.0);
    let color = clamp(base_color, vec3f(0.0), vec3f(1.0));
    let f0 = mix(vec3f(clamp(dielectric_f0, 0.0, 1.0)), color, metal);
    let e = mix(probe_e * clamp(material_ao, 0.0, 1.0), measured_e, clamp(measured_coverage, 0.0, 1.0));
    return e * (vec3f(1.0) - f0) * (1.0 - metal) * color / PI + specular_l * clamp(specular_visibility, 0.0, 1.0);
}
fn dielectric_slab(cos_theta: f32, ior: f32, optical_depth: f32) -> vec3f {
    let ci = clamp(abs(cos_theta), 0.0, 1.0);
    let eta = max(1.00001, ior);
    let ct = sqrt(max(0.0, 1.0 - (1.0 - ci * ci) / (eta * eta)));
    let rs = (ci - eta * ct) / (ci + eta * ct);
    let rp = (eta * ci - ct) / (eta * ci + ct);
    let f = 0.5 * (rs * rs + rp * rp);
    if (f >= 0.9999999) { return vec3f(1.0, 0.0, 0.0); }
    let t = exp(-max(0.0, optical_depth) / max(ct, 1e-10));
    let den = 1.0 - f * f * t * t;
    let R = f + (1.0 - f) * (1.0 - f) * f * t * t / den;
    let T = (1.0 - f) * (1.0 - f) * t / den;
    return vec3f(R, T, max(0.0, 1.0 - R - T));
}
