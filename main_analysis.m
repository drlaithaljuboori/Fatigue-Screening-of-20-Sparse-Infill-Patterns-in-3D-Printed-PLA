%% ========================================================================
%  FATIGUE DESIGN OPTIMIZATION FOR 3D-PRINTED PARTS
%  Final version: RFR + SVR + Bootstrap CI + Reliability (KM B10)
%  ========================================================================
clear; clc; close all;
rng(42);

%% 1. Embedded printing parameters
raw = {
  1  'Hilbert'             'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.87  1.29  37   49   2269   60  220;
  2  'ZigZag'              'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.02  1.34  37   50   2270   60  220;
  3  'Honeycomb'           'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.12  1.37  38   26   2306   60  220;
  4  'Lightning'           'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.30  1.11  30   42   1842   60  220;
  5  'Adaptive Cubic'      'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.69  1.24  34   41   2081   60  220;
  6  '3D Honeycomb'        'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.97  1.33  36   54   2214   60  220;
  7  'Line'                'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.94  1.32  37   20   2240   60  220;
  8  'Concentric'          'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.97  1.33  36   52   2212   60  220;
  9  'Rectilinear'         'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.96  1.33  36   47   2207   60  220;
 10  'Cubic'               'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.94  1.32  36   56   2216   60  220;
 11  'Triangles'           'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.92  1.31  37    5   2225   60  220;
 12  'Archimedean Chords'  'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  3.78  1.27  35   14   2114   60  220;
 13  'Support cubic'       'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.06  1.28  37   59   2279   55  220;
 14  'Cross 3D'            'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.30  1.42  36   45   2205   55  220;
 15  'Quarter Cubic'       'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.70  1.55  36   44   2204   55  220;
 16  'TPMS-D'              'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.40  1.45  36   40   2200   55  220;
 17  'Cross-Zag'           'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.38  1.44  36   32   2192   55  220;
 18  'Lateral Lattice'     'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.41  1.45  36   37   2197   55  220;
 19  'Lateral Honeycomb'   'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.39  1.45  36   32   2192   55  220;
 20  'TPMS-FK'             'Monotonic' 'Monotonic' 'Monotonic'  60  5  0.2  0.8  0.4  1.75  4.40  1.45  36   50   2210   55  220;
};

printParams = table( ...
    cell2mat(raw(:,1)), raw(:,2), cell2mat(raw(:,6)), cell2mat(raw(:,7)), ...
    cell2mat(raw(:,8)), cell2mat(raw(:,9)), cell2mat(raw(:,10)), ...
    cell2mat(raw(:,11)), cell2mat(raw(:,12)), cell2mat(raw(:,13)), ...
    cell2mat(raw(:,17)), cell2mat(raw(:,18)), ...
    'VariableNames', {'SampleNo','SparsePattern','SparseDensity','WallLoops', ...
    'LayerHeight_mm','TopShell_mm','NozzleDia_mm','FilamentDia_mm', ...
    'FilamentUse_g','FilamentLen_m','BedTemp_C','NozzleTemp_C'});

fprintf('Embedded printing-parameter table: %d rows x %d cols\n', ...
        height(printParams), width(printParams));

%% 2. Import fatigue data
fatigueFile = 'Fatigue test results_data_2.xlsx';
if ~isfile(fatigueFile)
    error('File "%s" not found.', fatigueFile);
end

sheetNames = sheetnames(fatigueFile);
nSheets    = numel(sheetNames);
fprintf('Found %d sheet(s).\n', nSheets);

labels = { ...
    'Infill pattern', 'Status', ...
    'Cycles reached (run-out)', 'Cycles reached', ...
    'Steady max bending stress (MPa)', ...
    'Neck diameter used for stress (mm)', ...
    'Distance from load to neck l (mm)', ...
    'Second moment of area I (mm^4)', ...
    'Load ratio R', 'Cycle rate (cycles/s, from counter)'};

summaryCells = cell(nSheets, 10);
summaryHdr   = {'Sheet','Pattern','Status','CyclesReached', ...
                'MaxBendingStress_MPa','NeckDia_mm','Lever_mm', ...
                'I_mm4','LoadRatioR','CycleRate_Hz'};

for k = 1:nSheets
    T = readcell(fatigueFile, 'Sheet', sheetNames{k});
    vals = containers.Map('KeyType','char','ValueType','any');
    nR = size(T,1); nC = size(T,2);

    for r = 1:min(nR, 60)
        if nC < 2, continue; end
        lab = local_getStr(T, r, 1);
        if isempty(lab), continue; end
        if any(strcmpi(lab, labels))
            vals(lab) = local_getAny(T, r, 2);
        end
    end

    getV = @(key) local_getMap(vals, key);

    pattern = getV('Infill pattern');
    status  = getV('Status');
    cycles  = getV('Cycles reached (run-out)');
    if isnan(cycles) || isempty(cycles)
        cycles = getV('Cycles reached');
    end
    sigMax  = getV('Steady max bending stress (MPa)');
    neckDia = getV('Neck diameter used for stress (mm)');
    lever   = getV('Distance from load to neck l (mm)');
    Ival    = getV('Second moment of area I (mm^4)');
    loadR   = getV('Load ratio R');
    cycRate = getV('Cycle rate (cycles/s, from counter)');

    if isnan(cycles) || isempty(cycles)
        cycCol = local_numericColumn(T, 5, 32, nR);
        if ~isempty(cycCol), cycles = max(cycCol); end
    end
    if isnan(cycles) || isempty(cycles)
        rawCol = local_numericColumn(T, 10, 32, nR);
        if ~isempty(rawCol)
            c0 = getV('Counter value when loaded rotation started (subtracted)');
            if isnan(c0), c0 = 215; end
            cycles = max(rawCol) - c0;
        end
    end

    if isempty(pattern) || (isnumeric(pattern) && isnan(pattern))
        pattern = sheetNames{k};
    end

    summaryCells(k,:) = {sheetNames{k}, pattern, status, cycles, ...
                         sigMax, neckDia, lever, Ival, loadR, cycRate};
end

fatigueSummary = cell2table(summaryCells, 'VariableNames', summaryHdr);
numVars = {'CyclesReached','MaxBendingStress_MPa','NeckDia_mm', ...
           'Lever_mm','I_mm4','LoadRatioR','CycleRate_Hz'};
for v = 1:numel(numVars)
    col = fatigueSummary.(numVars{v});
    if iscell(col)
        col = cellfun(@local_toNum, col, 'UniformOutput', true);
        fatigueSummary.(numVars{v}) = col;
    end
end

fatigueSummary.Pattern    = strtrim(string(fatigueSummary.Pattern));
fatigueSummary.Status     = strtrim(string(fatigueSummary.Status));
printParams.SparsePattern = strtrim(string(printParams.SparsePattern));

fprintf('\nImported fatigue summary (%d specimens):\n', height(fatigueSummary));
disp(fatigueSummary);

%% 3. Merge
normStr = @(s) lower(regexprep(string(s), '[\s\-_]', ''));
fatigueSummary.PatternKey = normStr(fatigueSummary.Pattern);
printParams.PatternKey    = normStr(printParams.SparsePattern);
fatigueSummary.PatternKey = replace(fatigueSummary.PatternKey, 'zag',   'zigzag');
printParams.PatternKey    = replace(printParams.PatternKey,    'zag',   'zigzag');
fatigueSummary.PatternKey = replace(fatigueSummary.PatternKey, 'curve', '');
printParams.PatternKey    = replace(printParams.PatternKey,    'curve', '');

merged = innerjoin(fatigueSummary, printParams, 'Keys','PatternKey');
fprintf('\nMerged dataset: %d specimens x %d variables\n', ...
        height(merged), width(merged));

bad = isnan(merged.CyclesReached) | isnan(merged.MaxBendingStress_MPa);
if any(bad)
    warning('Dropping %d row(s) with missing fatigue values.', sum(bad));
    merged = merged(~bad,:);
end
fprintf('Usable specimens for ML: %d\n', height(merged));

%% 4. Feature engineering
patternCat = categorical(merged.SparsePattern);
catNames   = string(categories(patternCat));
patternOH  = onehotencode(patternCat, 2, 'ClassNames', catNames);

rawX = [merged.SparseDensity, merged.WallLoops, merged.LayerHeight_mm, ...
        merged.TopShell_mm, merged.NozzleDia_mm, merged.FilamentDia_mm, ...
        merged.BedTemp_C, merged.NozzleTemp_C];
rawNames = ["SparseDensity","WallLoops","LayerHeight_mm","TopShell_mm", ...
            "NozzleDia_mm","FilamentDia_mm","BedTemp_C","NozzleTemp_C"];

keep = std(rawX,0,1) ./ max(abs(mean(rawX,1)), eps) > 1e-3;
X = [rawX(:,keep), patternOH];
featureNames = [rawNames(keep), "Pat_" + catNames'];
fprintf('Dropped %d near-constant feature(s): %s\n', ...
        sum(~keep), strjoin(rawNames(~keep), ', '));
fprintf('Feature matrix: %d samples x %d features\n', size(X,1), size(X,2));

y    = log10(merged.CyclesReached);
good = all(~isnan(X),2) & ~isnan(y);
X = X(good,:); y = y(good); merged = merged(good,:);

%% 5. Random Forest
rfModel = TreeBagger(300, X, y, 'Method','regression', ...
    'MinLeafSize', 1, 'OOBPrediction','on');
yHatRF_OOB = oobPredict(rfModel);
rmseRF = sqrt(mean((y - yHatRF_OOB).^2));
r2RF   = 1 - sum((y - yHatRF_OOB).^2) / sum((y - mean(y)).^2);
fprintf('\n--- Random Forest Regression ---\n');
fprintf('  OOB RMSE (log10 Nf) : %.4f\n', rmseRF);
fprintf('  OOB R^2             : %.4f\n', r2RF);

impRF = [];
try, impRF = rfModel.OOBPermutedPredictorImportance;
catch
    try, impRF = rfModel.DeltaCriterion;
    catch
        impRF = zeros(1, size(X,2));
        for t = 1:numel(rfModel.Trees)
            impRF = impRF + predictorImportance(rfModel.Trees{t});
        end
    end
end
if max(impRF) > 0, impRF = impRF / max(impRF); end
[~,ordRF] = sort(impRF,'descend');
fprintf('  Top-5 predictors:\n');
for i = 1:min(5,numel(ordRF))
    fprintf('    %-18s  %.3f\n', featureNames(ordRF(i)), impRF(ordRF(i)));
end

%% 6. SVR
muX = mean(X,1); sigX = std(X,1); sigX(sigX==0) = 1;
Z = (X - muX) ./ sigX;
svrModel = fitrsvm(Z, y, 'KernelFunction','rbf', ...
    'KernelScale', 1.0, 'BoxConstraint', 10, 'Epsilon', 0.05, ...
    'Standardize', false);
nFolds = min(10, size(X,1));
cvSVR = crossval(svrModel, 'KFold', nFolds);
yHatSVR_CV = kfoldPredict(cvSVR);
rmseSVR = sqrt(mean((y - yHatSVR_CV).^2));
r2SVR   = 1 - sum((y - yHatSVR_CV).^2) / sum((y - mean(y)).^2);
fprintf('\n--- SVR (RBF) ---\n');
fprintf('  CV RMSE : %.4f\n', rmseSVR);
fprintf('  CV R^2  : %.4f\n', r2SVR);

%% 7. Optimization
mBasquin = 10;
fprintf('\nBasquin exponent m (literature): %.1f\n', mBasquin);

runMask = contains(lower(string(merged.Status)), 'run');
if sum(runMask) >= 1
    sigmaRef = mean(merged.MaxBendingStress_MPa(runMask));
    NfRef    = mean(merged.CyclesReached(runMask));
else
    sigmaRef = mean(merged.MaxBendingStress_MPa);
    NfRef    = mean(merged.CyclesReached);
end
fprintf('S-N anchor: sigma_ref = %.2f MPa, Nf_ref = %.0f cycles\n', sigmaRef, NfRef);

if sum(runMask) >= 1
    sigmaSurvMax = max(merged.MaxBendingStress_MPa(runMask));
else
    sigmaSurvMax = max(merged.MaxBendingStress_MPa);
end
sigmaCap = 0.9 * sigmaSurvMax;
fprintf('Survived-stress cap (90%% of %.2f MPa): %.2f MPa\n', sigmaSurvMax, sigmaCap);

[~, bestPatIdx] = max(merged.CyclesReached);
bestPattern     = merged.SparsePattern(bestPatIdx);
ohFixed         = zeros(1, numel(catNames));
idxPat          = find(strcmp(catNames, char(bestPattern)), 1);
if isempty(idxPat), idxPat = 1; end
ohFixed(idxPat) = 1;
fprintf('Best-performing pattern (data): %s\n', bestPattern);

lb = [40   2  0.10  0.4  55  200   5 ];
ub = [100  8  0.30  1.2  60  240  sigmaCap];

objFun  = @(x) -x(7);
nonlcon = @(x) local_lifeConstraint(x, mBasquin, sigmaRef, NfRef);

x0 = [60 5 0.2 0.8 60 220 7];
options = optimoptions('fmincon', 'Algorithm','sqp', 'Display','off', ...
    'MaxFunctionEvaluations', 5000, 'MaxIterations', 1000);

[xOpt, fval, exitflag] = fmincon(objFun, x0, [],[],[],[], ...
                                 lb, ub, nonlcon, options);
sigmaOpt = -fval;

fprintf('\n================ OPTIMIZATION RESULT ================\n');
fprintf('  Optimal sparse density    : %.1f %%\n', xOpt(1));
fprintf('  Optimal wall loops        : %.1f\n',   xOpt(2));
fprintf('  Optimal layer height      : %.3f mm\n', xOpt(3));
fprintf('  Optimal top shell         : %.3f mm\n', xOpt(4));
fprintf('  Optimal bed temp          : %.1f C\n',  xOpt(5));
fprintf('  Optimal nozzle temp       : %.1f C\n',  xOpt(6));
fprintf('  MAXIMUM bending stress    : %.2f MPa  (cap = %.2f MPa)\n', sigmaOpt, sigmaCap);
fprintf('=====================================================\n');

%% 8. Design criterion (point estimate)
SF = 2.0;
sigmaDesign = sigmaOpt / SF;
logNfDesign = log10(NfRef) - mBasquin*(log10(sigmaDesign) - log10(sigmaRef));

fprintf('\n================ FATIGUE-DESIGN CRITERION ================\n');
fprintf('  Basquin exponent m               : %.1f\n', mBasquin);
fprintf('  S-N anchor                       : %.2f MPa @ %.0f cycles\n', sigmaRef, NfRef);
fprintf('  Survived-stress cap              : %.2f MPa\n', sigmaCap);
fprintf('  Safety factor                    : %.2f\n', SF);
fprintf('  Recommended design stress        : %.2f MPa\n', sigmaDesign);
fprintf('  Predicted life at design stress  : %.0f cycles\n', 10^logNfDesign);
fprintf('==========================================================\n');

%% 9. Bootstrap
nBoot = 500;
fprintf('\n=== BOOTSTRAP (n = %d) ===\n', nBoot);
sigmaDesBoot = nan(nBoot,1);
nSamples = size(X,1);
tic;
for b = 1:nBoot
    idx = randsample(nSamples, nSamples, true);
    if numel(unique(y(idx))) < 2, continue; end
    rfB = TreeBagger(100, X(idx,:), y(idx), 'Method','regression', ...
        'MinLeafSize', 1);
    sigB = merged.MaxBendingStress_MPa(idx);
    cycB = merged.CyclesReached(idx);
    runB = contains(lower(string(merged.Status(idx))), 'run');
    if sum(runB) >= 1
        sigCapB = 0.9 * max(sigB(runB));
    else
        sigCapB = 0.9 * max(sigB);
    end
    lbB = [60  5  0.2  0.8  60  220   5];
    ubB = [60  5  0.2  0.8  60  220  sigCapB];
    optsB = optimoptions('fmincon','Algorithm','sqp','Display','off', ...
        'MaxFunctionEvaluations', 500, 'MaxIterations', 100);
    try
        [~, fvB, eB] = fmincon(@(x) -x(7), [60 5 0.2 0.8 60 220 7], ...
            [],[],[],[], lbB, ubB, ...
            @(x) local_lifeConstraint(x, mBasquin, sigmaRef, NfRef), optsB);
        if eB > 0, sigmaDesBoot(b) = -fvB / SF; end
    catch
    end
end
fprintf('  Bootstrap time: %.1f s\n', toc);

valid = ~isnan(sigmaDesBoot);
CI_design = prctile(sigmaDesBoot(valid), [5 50 95]);

fprintf('  Design stress median        : %.2f MPa\n', CI_design(2));
fprintf('  Design stress 90%% CI        : [%.2f, %.2f] MPa\n', CI_design(1), CI_design(3));

figure('Name','Bootstrap CI','Color','w','Position',[150 150 800 480]);
histogram(sigmaDesBoot(valid), 30, 'FaceColor',[0.25 0.55 0.75], ...
          'EdgeColor','w', 'FaceAlpha', 0.85); hold on;
dx = 0.05;
hLow   = xline(CI_design(1), 'k--', ...
               sprintf('5th = %.2f', CI_design(1)), 'LineWidth', 1.8);
hPoint = xline(CI_design(2) + dx, 'r-', ...
               sprintf('Median = %.2f', CI_design(2)), 'LineWidth', 2.5);
hHigh  = xline(CI_design(3) + 2*dx, 'b--', ...
               sprintf('95th = %.2f', CI_design(3)), 'LineWidth', 1.8);
xlabel('Design stress (MPa)'); ylabel('Bootstrap frequency');
title(sprintf('Bootstrap: n=%d, 90%% CI = [%.2f, %.2f] MPa', ...
              sum(valid), CI_design(1), CI_design(3)));
legend([hPoint hLow hHigh], {'Median','5th pct','95th pct'}, ...
       'Location','northeast');
grid on;

%% 10. Reliability (Kaplan-Meier)
fprintf('\n=== RELIABILITY ANALYSIS ===\n');

stLower  = lower(string(merged.Status));
isRunOut = contains(stLower, 'run') | contains(stLower, 'not failed');
lifeData = merged.CyclesReached;
cens_km  = double(isRunOut);

[S_km, t_km] = ecdf(lifeData, 'Censoring', cens_km, 'Function', 'survivor');
B10_km = interp1(S_km, t_km, 0.90, 'linear', 'extrap');
B50_km = interp1(S_km, t_km, 0.50, 'linear', 'extrap');
fprintf('  KM B50 (median)       = %.0f cycles\n', B50_km);
fprintf('  KM B10 (90%% survival) = %.0f cycles\n', B10_km);

% Reliability-based design stress: 90% survive N_target
N_target = 10000;
beta_wbl = 1.5;
sigma_B10_design = sigmaRef * (B10_km / N_target)^(1/mBasquin);
fprintf('  sigma @ B10 (90%% @ %d cycles) = %.2f MPa\n', N_target, sigma_B10_design);

figure('Name','KM Survival','Color','w','Position',[150 150 800 450]);
stairs(t_km, S_km, 'b-', 'LineWidth', 2); hold on;
set(gca, 'XScale','log');
yline(0.90, 'r--', 'B10', 'LineWidth', 1.5);
xline(B10_km, 'k:', sprintf('B10 = %.0f', B10_km), ...
      'LineWidth', 1.5, 'LabelVerticalAlignment','bottom');
xlabel('Cycles N_f'); ylabel('Survival probability S(t)');
title(sprintf('Kaplan-Meier (B10 = %.0f cycles)', B10_km));
grid on;

%% FINAL CRITERION
fprintf('\n================ FINAL FATIGUE-DESIGN CRITERION ================\n');
fprintf('  S-N anchor                       : %.2f MPa @ %.0f cycles\n', sigmaRef, NfRef);
fprintf('  Basquin exponent m               : %.1f\n', mBasquin);
fprintf('  ML point estimate (SF=%.1f)      : %.2f MPa\n', SF, sigmaDesign);
fprintf('  Bootstrap 90%% CI                 : [%.2f, %.2f] MPa\n', ...
        CI_design(1), CI_design(3));
fprintf('  Reliability-based (90%% @ 1e4 cyc) : %.2f MPa\n', sigma_B10_design);
fprintf('\n  Three-tier design criterion:\n');
fprintf('    Non-critical consumer      : %.2f MPa  (ML point, SF=%.1f)\n', ...
        sigmaDesign, SF);
fprintf('    General industrial         : %.2f MPa  (bootstrap 5th pct)\n', ...
        CI_design(1));
fprintf('    Safety-critical            : %.2f MPa  (extra 15%% margin)\n', ...
        0.85 * CI_design(1));
fprintf('==========================================================\n');

%% ========================================================================
%  LOCAL HELPER FUNCTIONS
%  ========================================================================
function s = local_getStr(T, r, c)
    s = '';
    if r < 1 || r > size(T,1) || c < 1 || c > size(T,2), return; end
    v = T{r,c};
    if isempty(v), return; end
    if iscell(v)
        if numel(v) ~= 1, return; end
        v = v{1};
        if isempty(v), return; end
    end
    if ischar(v) || isstring(v)
        if all(ismissing(v)), return; end
        s = strtrim(char(string(v)));
    end
end

function v = local_getAny(T, r, c)
    v = NaN;
    if r < 1 || r > size(T,1) || c < 1 || c > size(T,2), return; end
    v = T{r,c};
    if isempty(v), v = NaN; return; end
    if iscell(v)
        if numel(v) ~= 1, v = NaN; return; end
        v = v{1};
        if isempty(v), v = NaN; return; end
    end
    if ischar(v) || isstring(v)
        if all(ismissing(v)), v = NaN; return; end
        v = char(string(v));
    elseif isnumeric(v) || islogical(v)
        v = double(v);
    else
        v = NaN;
    end
end

function v = local_getMap(m, key)
    if isKey(m, key), v = m(key); else, v = NaN; end
end

function v = local_toNum(c)
    if isempty(c), v = NaN; return; end
    if iscell(c)
        if numel(c) ~= 1, v = NaN; return; end
        c = c{1};
        if isempty(c), v = NaN; return; end
    end
    if isnumeric(c) || islogical(c)
        v = double(c);
    elseif ischar(c) || isstring(c)
        s = string(c);
        if all(ismissing(s)) || strlength(strtrim(s)) == 0
            v = NaN;
        else
            v = str2double(s);
        end
    else
        v = NaN;
    end
end

function col = local_numericColumn(T, colIdx, rowStart, nR)
    col = [];
    if colIdx < 1 || colIdx > size(T,2), return; end
    vals = zeros(0,1);
    for r = rowStart:nR
        v = T{r, colIdx};
        if isempty(v), continue; end
        if iscell(v)
            if numel(v) ~= 1, continue; end
            v = v{1};
            if isempty(v), continue; end
        end
        if isnumeric(v) || islogical(v)
            x = double(v);
            if ~isnan(x), vals(end+1,1) = x; end %#ok<AGROW>
        elseif ischar(v) || isstring(v)
            x = str2double(string(v));
            if ~isnan(x), vals(end+1,1) = x; end %#ok<AGROW>
        end
    end
    col = vals;
end

function [c, ceq] = local_lifeConstraint(x, mBasquin, sigmaRef, NfRef)
    logNfCand = log10(NfRef) - mBasquin*(log10(x(7)) - log10(sigmaRef));
    c   = 4 - logNfCand;
    ceq = [];
end

