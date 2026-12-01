%% ONE-CELL REPRODUCTION  --  press Run (F5) or Ctrl+Enter in this cell
% Second Hankel determinant and Fekete-Szego problem for analytic functions
% associated with a fractional power of a beta-type integral operator
% (F. O. Salman).  MATLAB companion code: recomputes every table and figure of
% the paper, prints an explanation of each step, and compares the numbers with
% the values printed in the manuscript.
%
%   Output:  results/figures/*.png,  results/tables/*.csv,  results/run_log.txt
%   Needs :  base MATLAB only (R2016b or newer; also runs in GNU Octave >= 7).
%   Time  :  about 1-3 minutes.
clear; close all; clc;

cfg.seed        = 2026;       % random seed used in the paper
cfg.N           = 2e5;        % number of random Caratheodory functions (Section 5.2)
cfg.nStarts     = 80;         % Nelder-Mead starting points per tau (Lemma 6 check)
cfg.showFigures = true;       % false: draw off-screen, only save PNG files
cfg.saveFigures = true;
cfg.pairsTable1 = [1 1; 2 1; 1 2; 0.5 1.5; 3 2];   % (m,j): Alexander, Libera, ...

if ~isempty(getenv('HB_HEADLESS')), cfg.showFigures = false; end      % batch runs
if ~isempty(getenv('HB_QUICK')),    cfg.N = 2e4;  cfg.nStarts = 6; end % smoke test

root = fileparts(mfilename('fullpath'));
if isempty(root), root = pwd; end
if exist(fullfile(root, 'src'), 'dir'), addpath(fullfile(root, 'src')); end
cfg.outdir = fullfile(root, 'results');
if ~exist(fullfile(cfg.outdir, 'figures'), 'dir'), mkdir(fullfile(cfg.outdir, 'figures')); end
if ~exist(fullfile(cfg.outdir, 'tables'),  'dir'), mkdir(fullfile(cfg.outdir, 'tables'));  end
logfile = fullfile(cfg.outdir, 'run_log.txt');
if exist(logfile, 'file'), diary off; delete(logfile); end
diary(logfile);

fprintf('Hankel / Fekete-Szego bounds for the class R^alpha_{m,j}(beta) -- reproduction run\n');
fprintf('seed = %d,  N = %d,  Nelder-Mead starts = %d\n', cfg.seed, cfg.N, cfg.nStarts);
tStart = tic;
chk = struct('label', {}, 'err', {}, 'tol', {}, 'ok', {});

chk = hb_sec1_operator(cfg, chk);       % Sec. 2.2  operator, multipliers, Table 1
chk = hb_sec2_class(cfg, chk);          % Sec. 2.3  the class and its extremal maps
chk = hb_sec3_lemmas(cfg, chk);         % Sec. 3    Lemmas 6-7, Figure 3
chk = hb_sec4_bounds(cfg, chk);         % Sec. 4    Theorems 1-5, Table 2, Figures 1-2
chk = hb_sec5_montecarlo(cfg, chk);     % Sec. 5.2  Monte Carlo, Table 3, Figure 4
chk = hb_sec6_applications(cfg, chk);   % Sec. 6    Tables 4-5, truncation, admissibility

nOK = sum([chk.ok]);
fprintf('\n=== SUMMARY: %d of %d reproducibility checks passed (%.1f s) ===\n', nOK, numel(chk), toc(tStart));
for k = find(~[chk.ok])
    fprintf('   FAILED: %s (deviation %.3g, tolerance %.1g)\n', chk(k).label, chk(k).err, chk(k).tol);
end
fprintf('Output: results/figures (PNG), results/tables (CSV), results/run_log.txt\n');
diary off;
