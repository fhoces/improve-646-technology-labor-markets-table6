1;
% Driver for GNU Octave of the authors' model (Code/Model of the replication package).
% The authors' main script, run_ge_aggregates_with_products.m, uses MATLAB's table and string types, which Octave lacks.
% This driver does the same steps in the same order with plain arrays. It calls the authors' five numerical files
% unchanged (calibrate_zbar, solve_task_wages, ge_resid_aftershock, ge_forward_eval_aftershock, Yf_from_wq), and it reads
% the parameter block and the two helper formulas (Wof_fun, Lof_fun) from the authors' script itself, so no parameter
% value is typed here.
%
% Usage: octave-cli --norc driver.m <model_dir> <modeldata_dir> <out_dir> "<types>" [nu|-] [delta|-]
%   types: any of 1 2 3 4 (the scenarios of the authors' script). nu, delta: optional overrides (tests, recalibration).

args = argv();
if numel(args) < 4
  error('usage: driver.m <model_dir> <modeldata_dir> <out_dir> "<types>" [nu|-] [delta|-]');
end
model_dir = make_absolute_filename(args{1});
data_dir  = make_absolute_filename(args{2});
out_root  = make_absolute_filename(args{3});
types     = str2num(args{4});
nu_over = NaN; delta_over = NaN;
if numel(args) >= 5 && ~strcmp(args{5}, '-'), nu_over = str2double(args{5}); end
if numel(args) >= 6 && ~strcmp(args{6}, '-'), delta_over = str2double(args{6}); end

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'standins'));
addpath(fullfile(here, 'octave'));
addpath(model_dir);
pkg load statistics;  % not needed by the numerical files; loaded so that nothing else is missing

main_file = fullfile(model_dir, 'run_ge_aggregates_with_products.m');
if exist(main_file, 'file') ~= 2, error('input missing: %s', main_file); end
src   = fileread(main_file);
lines = strsplit(src, "\n");
i1 = find(~cellfun(@isempty, regexp(lines, '^\s*for type = 1:4')), 1);
i2 = find(~cellfun(@isempty, regexp(lines, '^%% -+ Calibrate')), 1);
if isempty(i1) || isempty(i2), error('parameter block not found in the authors'' script'); end
block = strjoin(lines(i1+1:i2-1), "\n");
% settings above the loop of the authors' script (do_full_ge and others), without its "clear; clc;" line
pre = lines(1:i1-1);
pre = pre(cellfun(@isempty, regexp(pre, '^\s*clear')));
eval(strjoin(pre, "\n"));
if ~isnan(nu_over)
  block2 = regexprep(block, 'params\.nu\s*=\s*[^;]*;', sprintf('params.nu = %.12g;', nu_over), 'once');
  if strcmp(block2, block), error('nu line not found in the parameter block'); end
  block = block2;
end
if ~isnan(delta_over)
  block = regexprep(block, '\ndelta\s*=\s*[^;]*;', sprintf('\ndelta = %.12g;', delta_over), 'once');
end
iw = find(~cellfun(@isempty, regexp(lines, '^Wof_fun\s*=')), 1);
il = find(~cellfun(@isempty, regexp(lines, '^Lof_fun\s*=')), 1);
if isempty(iw) || isempty(il), error('helper formulas not found in the authors'' script'); end
eval(lines{iw}); eval(lines{il});

if ~exist(out_root, 'dir'), mkdir(out_root); end
cd(out_root);

for type = types
  t_start = time();
  eval(block);                       % authors' parameters for this type (params, delta, readcog, scenario, files)
  out_dir = fullfile(out_root, 'outputs');
  if ~exist(out_dir, 'dir'), mkdir(out_dir); end
  [~, b1, e1] = fileparts(file_tasks); file_tasks = fullfile(data_dir, [b1 e1]);
  [~, b2, e2] = fileparts(file_dist);  file_dist  = fullfile(data_dir, [b2 e2]);
  [~, b3, e3] = fileparts(file_prod);  file_prod  = fullfile(data_dir, [b3 e3]);
  scenario = char(scenario);
  fprintf('type %d: scenario %s, readcog %d, nu %.6g, theta %.4g, delta %.6g, elastalphaF %.6g\n', ...
          type, scenario, readcog, params.nu, params.theta, delta, elastalphaF);

  % ----------------- Load data -----------------
  Tt = read_csv_struct(file_tasks);
  t_soc = str2double(Tt.soc); t_imp = str2double(Tt.taskimportance); t_exp = str2double(Tt.exposure);
  Td = read_csv_struct(file_dist);
  d_naics = Td.naics; d_soc = str2double(Td.soc); d_wbs = str2double(Td.wagebillshare);
  Tp = read_csv_struct(file_prod);
  p_naics = Tp.naics; p_ratio = str2double(Tp.AI_ratio);

  firms = unique(d_naics);
  numF  = numel(firms);
  if ~isequal(firms(:), p_naics(:))
    error('industry order of the product file differs from the sorted industries');
  end

  % --- Pick the first NAICS that actually has task rows (calibration of zbar) ---
  found = false;
  for f = 1:numF
    rows_f = find(strcmp(d_naics, firms{f}));
    socs_f = unique(d_soc(rows_f));
    tmp_alphaJ = {}; tmp_alphaO = [];
    for o = 1:numel(socs_f)
      tr = find(t_soc == socs_f(o));
      if isempty(tr), continue; end
      tmp_alphaJ{end+1,1} = t_imp(tr);
      tmp_alphaO(end+1,1) = d_wbs(rows_f(d_soc(rows_f) == socs_f(o)));
    end
    if ~isempty(tmp_alphaJ)
      alphaJ = tmp_alphaJ; alphaO = tmp_alphaO; target_naics = firms{f}; found = true; break;
    end
  end
  if ~found, error('No NAICS found with at least one SOC that has tasks.'); end
  alphaO = alphaO ./ sum(alphaO);
  cal = calibrate_zbar(alphaJ, alphaO, params.factor_cost, params.factor_cost, params);
  params.zbar = cal.zbar;
  fprintf('Calibrated zbar = %.6f using NAICS %s\n', params.zbar, target_naics);

  alphaOf_all = cell(numF,1); alphaJ_all = cell(numF,1); kept_socs_all = cell(numF,1);
  Q_init_all = cell(numF,1); Q_after_all = cell(numF,1); W_before_all = cell(numF,1);
  Wof_before_all = cell(numF,1); Zf_before_all = nan(numF,1); details_before_all = cell(numF,1);

  % alpha_f: the authors sum the column indwagebillshare over the rows of each industry, then normalize
  alphaF = zeros(numF,1);
  for f = 1:numF
    idx = strcmp(d_naics, firms{f});
    alphaF(f) = nansum(str2double(Td.indwagebillshare(idx)));
  end
  alphaF = alphaF / sum(alphaF);

  for f = 1:numF
    rows_f = find(strcmp(d_naics, firms{f}));
    socs_f = unique(d_soc(rows_f));
    if isempty(socs_f), continue; end
    Q_init = {}; alphaJ = {}; exposure = {}; kept_socs = [];
    for o = 1:numel(socs_f)
      tr = find(t_soc == socs_f(o));
      if isempty(tr), continue; end
      alphaJ{end+1,1}   = t_imp(tr);
      exposure{end+1,1} = t_exp(tr);
      Q_init{end+1,1}   = params.factor_cost .* ones(numel(tr),1);
      kept_socs(end+1,1) = socs_f(o);
    end
    O = numel(Q_init);
    if O == 0, continue; end
    alphaO = zeros(O,1);
    for o = 1:O
      r = rows_f(d_soc(rows_f) == kept_socs(o));
      alphaO(o) = d_wbs(r(1));
    end
    alphaO = alphaO ./ sum(alphaO);
    w0 = [];
    if use_q_as_initial_guess, w0 = Q_init; end
    [W_before, Zf_before, ~, details_before] = solve_task_wages(Q_init, alphaJ, alphaO, alphaF(f), params, w0);
    W_before_all{f} = W_before; alphaOf_all{f} = alphaO; alphaJ_all{f} = alphaJ; kept_socs_all{f} = kept_socs;
    Q_init_all{f} = Q_init; Zf_before_all(f) = Zf_before; details_before_all{f} = details_before;
    Q_after = cell(O,1);
    for o = 1:O
      Q_after{o} = exp(-exposure{o} * delta) .* Q_init{o};
    end
    Q_after_all{f} = Q_after;
    Wof_b_vec = zeros(O,1);
    for o = 1:O
      Wof_b_vec(o) = Wof_fun(W_before{o}, alphaJ{o}, params.beta);
    end
    Wof_before_all{f} = Wof_b_vec;
  end
  disp('Solved Initial wages'); fflush(stdout);

  % ----------------- Baseline aggregates and Phi -----------------
  zeta = params.zeta; chi = params.chi; theta = params.theta;
  S_W = 0.0;
  for f = 1:numF
    if isempty(alphaOf_all{f}), continue; end
    aOf = alphaOf_all{f}; Wof = Wof_before_all{f};
    for o = 1:numel(Wof)
      S_W = S_W + alphaF(f) * aOf(o) * (Wof(o)^(1+zeta));
    end
  end
  Wbar0 = S_W^(1/(1+zeta));
  Yf0 = nan(numF,1);
  for f = 1:numF
    if isempty(details_before_all{f}) || ~isfield(details_before_all{f},'Yf') || isempty(details_before_all{f}.Yf)
      [Yf0(f), ~] = Yf_from_wq(W_before_all{f}, Q_init_all{f}, alphaJ_all{f}, alphaOf_all{f}, alphaF(f), params);
    else
      Yf0(f) = details_before_all{f}.Yf;
    end
  end
  sF0 = sum((alphaF(:).^(1/theta)) .* (Yf0(:).^((theta-1)/theta)));
  Ybar0 = sF0^(theta/(theta-1));
  zbar0 = params.zbar;
  phi = params.phi; sigma = params.sigma;
  Phi = ( zbar0 * Ybar0 / ( (1 + sigma*phi)^(sigma*phi) * Wbar0^(1 + phi - zeta - phi^2*sigma*(1 - sigma)) ) )^(1 + sigma*phi);
  params.Phi = Phi;
  fprintf('Calibrated Phi = %.8g\n', Phi);
  Nbar0 = Phi^(1/(1+sigma*phi)) * (Wbar0)^(phi*(1-sigma)/(1+sigma*phi));

  % ----------------- Average cost improvement -----------------
  avgDeltaQ = zeros(numel(alphaOf_all),1);
  for f = 1:numel(alphaOf_all)
    aO = alphaOf_all{f}; Qa = Q_after_all{f}; Qb = Q_init_all{f};
    for o = 1:numel(aO)
      aJ = alphaJ_all{f}{o};
      for j = 1:numel(aJ)
        avgDeltaQ(f) = avgDeltaQ(f) + (log(Qa{o}(j)) - log(Qb{o}(j))) * aO(o) * aJ(j);
      end
    end
  end

  % ----------------- alpha_F responds to industry AI innovation -----------------
  alphaF_before = alphaF;
  dlogalphaF = p_ratio;
  for f = 1:numel(dlogalphaF)
    alphaF(f) = exp(elastalphaF * dlogalphaF(f)) * alphaF(f);
  end

  % ----------------- GE after the shock: Newton in (log gW, log gY) -----------------
  x = [0; 0]; tol = 1e-8; maxit = 20; h1 = 1e-4; h2 = 1e-4;
  resid = @(xv) ge_resid_aftershock(xv, params, alphaF, alphaOf_all, alphaJ_all, ...
                                    Q_after_all, W_before_all, zbar0, Ybar0, Wbar0, Ybar0, Wof_fun);
  if do_full_ge == 1
    for it = 1:maxit
      r = resid(x);
      fprintf('  Newton it %d: max|r| = %.3e (%.0f s)\n', it, max(abs(r)), time() - t_start); fflush(stdout);
      if max(abs(r)) < tol, break; end
      e1 = [1;0]; e2 = [0;1];
      r1 = resid(x + h1*e1); r2 = resid(x + h2*e2);
      J = [(r1 - r)/h1, (r2 - r)/h2];
      dx = -J\r; lam = 1.0; base = max(abs(r));
      for ls = 1:8
        xt = x + lam*dx;
        if max(abs(resid(xt))) < base, x = xt; break; end
        lam = lam/2;
      end
      if lam < 1/256, x = x + 1e-3*dx; end
    end
  end
  [Wbar_after, Ybar_after, Nbar_after, Wof_after_all, Zf_after_all, Yf_after_all] = ge_forward_eval_aftershock( ...
      x, params, alphaF, alphaOf_all, alphaJ_all, Q_after_all, W_before_all, zbar0, Ybar0, Wof_fun);
  gW = exp(x(1)); gY = exp(x(2));
  gN = gW^(params.phi*(1-params.sigma)/(1+params.phi*params.sigma));
  S  = gW^(1 + params.phi - params.zeta) * gN^(-params.phi*params.sigma) / gY;

  % ----------------- Firm rows -----------------
  fr_naics = {}; fr = [];
  for f = 1:numF
    if isnan(Zf_before_all(f)) || isnan(Zf_after_all(f)), continue; end
    fr_naics{end+1,1} = firms{f};
    fr(end+1,:) = [Zf_before_all(f), Zf_after_all(f), log(Zf_after_all(f)) - log(Zf_before_all(f)), ...
                   log(Yf_after_all(f)) - log(Yf0(f)), avgDeltaQ(f), elastalphaF*dlogalphaF(f)];
  end

  % ----------------- After the shock with zbar and Z_f held at baseline -----------------
  Wof_after_fixed_all = cell(numF,1);
  for f = 1:numF
    if isempty(alphaOf_all{f}), continue; end
    params_fixed = params;
    params_fixed.zbar = zbar0; params_fixed.rhs_scale = 1.0;
    params_fixed.use_fixed_Zf = true; params_fixed.Zf_fixed = Zf_before_all(f);
    [W_after_fixed, ~] = solve_task_wages(Q_after_all{f}, alphaJ_all{f}, alphaOf_all{f}, alphaF(f), params_fixed, W_before_all{f});
    Wof_afix = zeros(numel(W_after_fixed),1);
    for o = 1:numel(W_after_fixed)
      Wof_afix(o) = Wof_fun(W_after_fixed{o}, alphaJ_all{f}{o}, params.beta);
    end
    Wof_after_fixed_all{f} = Wof_afix;
  end

  % ----------------- Occupation rows -----------------
  or_naics = {}; or_soc = []; orr = [];
  for f = 1:numF
    if isempty(alphaOf_all{f}), continue; end
    ks = kept_socs_all{f}; Wb = Wof_before_all{f}; Wa = Wof_after_all{f}; Wfx = Wof_after_fixed_all{f};
    aF = alphaF(f); aF_before = alphaF_before(f); aOv = alphaOf_all{f};
    for o = 1:numel(Wb)
      Lb  = Lof_fun(Wb(o), zbar0, Ybar0, aOv(o), aF_before, params.zeta);
      La  = Lof_fun(Wa(o), zbar0 * S, Ybar0 * gY, aOv(o), aF, params.zeta);
      Lfx = Lof_fun(Wfx(o), zbar0, Ybar0, aOv(o), aF, params.zeta);
      or_naics{end+1,1} = firms{f}; or_soc(end+1,1) = ks(o);
      orr(end+1,:) = [Wb(o), Wa(o), log(Wa(o)) - log(Wb(o)), Lb, La, log(La) - log(Lb), log(Lfx) - log(Lb)];
    end
  end

  % ----------------- Write CSVs (same names and columns as the authors') -----------------
  if readcog == 1
    tag = scenario;
  else
    tag = ['eloundou_' scenario];
  end
  write_csv_cols(fullfile(out_dir, ['firm_Z_summary_' tag '.csv']), ...
    {'naics','Z_f_before','Z_f_after','dlog_Z_f','dlog_Y_f','avg_dlog_q','dlog_alphaF'}, ...
    [{fr_naics}, num2cell(fr, 1)]);
  write_csv_cols(fullfile(out_dir, ['occupation_aggregates_' tag '.csv']), ...
    {'naics','soc','W_of_before','W_of_after','dlog_W_of','L_of_before','L_of_after','dlog_L_of','dlog_L_of_fixedZZ'}, ...
    [{or_naics, or_soc}, num2cell(orr, 1)]);
  write_csv_cols(fullfile(out_dir, ['aggregates_summary_' tag '.csv']), ...
    {'aggregate','baseline','after','dlog','growth'}, ...
    {{'Wbar';'Ybar';'Nbar'}, [Wbar0; Ybar0; Nbar0], [Wbar_after; Ybar_after; Nbar_after], ...
     [log(Wbar_after)-log(Wbar0); log(Ybar_after)-log(Ybar0); log(Nbar_after)-log(Nbar0)], [gW; gY; gN]});

  % ----------------- The authors' calibration check (type 1): model ratio against the target -----------------
  if type == 1
    Tc = read_csv_struct(fullfile(data_dir, 'TargetCoeffs.csv'));
    target_ratio = str2double(Tc.OLS{strcmp(Tc.label, 'Ratio 10yr')});
    if readcog == 1
      Tm = read_csv_struct(fullfile(data_dir, 'occupation_exposed_task_shares_cognitive_3cat.csv'));
    else
      Tm = read_csv_struct(fullfile(data_dir, 'occupation_exposed_task_shares_3cat.csv'));
    end
    m_soc = str2double(Tm.soc); m_mean = str2double(Tm.mean); m_var = str2double(Tm.variance);
    Xr = []; yr = [];
    for k = 1:numel(or_soc)
      fi = find(strcmp(fr_naics, or_naics{k}));   % inner join on naics
      mi = find(m_soc == or_soc(k));               % inner join on soc
      for a1 = fi(:)'
        for a2 = mi(:)'
          Xr(end+1,:) = [1, m_mean(a2)*delta, m_var(a2)*delta^2, fr(a1,3), fr(a1,6)];
          yr(end+1,1) = orr(k,6);
        end
      end
    end
    bb = regress(yr, Xr);
    ratio = bb(2) / sqrt(bb(3));
    fprintf('Model Ratio: %.10g\nTarget Ratio: %.10g\n', ratio, target_ratio);
    fid = fopen(fullfile(out_dir, sprintf('model_ratio_type%d.txt', type)), 'w');
    fprintf(fid, 'nu,model_ratio,target_ratio_in_TargetCoeffs,n_rows\n%.12g,%.12g,%.12g,%d\n', params.nu, ratio, target_ratio, numel(yr));
    fclose(fid);
  end
  fprintf('type %d done in %.0f s\n', type, time() - t_start); fflush(stdout);
end
