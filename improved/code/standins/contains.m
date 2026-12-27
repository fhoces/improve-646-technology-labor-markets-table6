function tf = contains(str, pat)
% Free stand-in for MATLAB's contains (one text, one pattern), for GNU Octave.
  tf = ~isempty(strfind(char(str), char(pat)));
end
