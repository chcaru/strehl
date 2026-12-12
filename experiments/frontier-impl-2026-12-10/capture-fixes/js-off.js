// Evaluates correctionOff from the phone page's script and prints what the run line gains.
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const line = src.split('\n').find(l => l.startsWith('function correctionOff'));
const correctionOff = eval('(' + line.replace(/^function correctionOff/, 'function') + ')');
const off = {plane: 2, reason: 'no check from the PC within 15 s'};
const cases = [
  ['older host, no retakes', {message: 'Plane 3 of 5 · focus 56340'}],
  ['retakes.off null', {message: 'Plane 3 of 5 · focus 56340', retakes: {off: null}}],
  ['off, during the run', {message: 'Plane 3 of 5 · focus 56340', retakes: {off}}],
  ['off, end message says it', {message: 'Complete · 5 planes / 20 RAWs on PC; metadata saved · error correction went off at plane 2: no check from the PC within 15 s; bad groups after it were not retaken', retakes: {off}}],
];
for (const [name, s] of cases) console.log(`${name}: ${JSON.stringify(s.message + correctionOff(s))}`);
