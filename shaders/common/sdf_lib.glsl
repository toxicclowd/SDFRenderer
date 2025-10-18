// Placeholder common SDF library (GLSL)
float sd_sphere(vec3 p, float r) { return length(p) - r; }
float sd_box(vec3 p, vec3 b) { vec3 d = abs(p) - b; return min(max(d.x,max(d.y,d.z)), 0.0) + length(max(d,0.0)); }
