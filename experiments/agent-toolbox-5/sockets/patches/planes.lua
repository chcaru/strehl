-- Asked once for each plane before it is read: is it merged?
-- p.number, p.first, p.last, p.noise (a list, finest size first)
-- Here: every plane from 30 to 100, and beyond that every third one.
function take(p)
  if p.number >= 30 and p.number <= 100 then return true end
  return p.number % 3 == 0
end
