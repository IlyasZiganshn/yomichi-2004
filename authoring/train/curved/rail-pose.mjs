// Metres of true track centreline, measured from the level crossing, heading east (increasing s).
// Continuous tangent, the middle 68 m of track remains straight. Distinct east and west portals are engineered on this alignment.
export function railPose(s) {
 const sign=s<0?-1:1, t=Math.max(0,Math.abs(s)-34), R=150, angle=55*Math.PI/180, a=Math.min(t/R,angle), b=Math.max(0,t-R*angle);
 return {x:t?sign*(34+R*Math.sin(a)+b*Math.cos(a)):s,z:-29.95+sign*(R*(1-Math.cos(a))+b*Math.sin(a)),dx:Math.cos(a),dz:Math.sin(a),y:.139};
}
