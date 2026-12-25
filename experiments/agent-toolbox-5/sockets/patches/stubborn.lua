-- A script that catches its own stop and goes on: there is no pcall in it.
function take(p) while true do pcall(function() while true do end end) end end
