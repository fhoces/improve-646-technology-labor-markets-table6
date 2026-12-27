function b = regress(y, X)
% Free stand-in for MATLAB's regress (Statistics Toolbox): OLS coefficients by least squares.
  b = X \ y;
end
