-- One step for the counter, no end for the clock: a pattern that has to go back 2^40 times.
function take(p) return true end
string.find(string.rep("a", 40), string.rep("a?", 40) .. string.rep("a", 40))
