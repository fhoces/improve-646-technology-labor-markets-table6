function s = nansum(x)
% Free stand-in for MATLAB's nansum (Statistics Toolbox): sum of the non-NaN entries.
  x = x(:); s = sum(x(~isnan(x)));
end
