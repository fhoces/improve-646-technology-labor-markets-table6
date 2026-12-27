function o = optimoptions(solver, varargin)
% Free stand-in for MATLAB's optimoptions (Optimization Toolbox), for GNU Octave.
% Maps the option names used by the authors' solve_task_wages.m to Octave optimset names.
  map = struct('FunctionTolerance','TolFun','StepTolerance','TolX', ...
               'MaxIterations','MaxIter','MaxFunctionEvaluations','MaxFunEvals', ...
               'Display','Display');
  args = {};
  for k = 1:2:numel(varargin)
    name = varargin{k};
    if isfield(map, name), name = map.(name); end
    args(end+1:end+2) = {name, varargin{k+1}};
  end
  o = optimset(args{:});
end
