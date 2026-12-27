function write_csv_cols(file, names, cols)
% Write columns (cellstr or numeric vectors) under a header line, numbers with 17 significant digits.
  n = numel(cols{1});
  fid = fopen(file, 'w');
  fprintf(fid, '%s\n', strjoin(names, ','));
  for i = 1:n
    parts = cell(1, numel(cols));
    for k = 1:numel(cols)
      c = cols{k};
      if iscell(c), parts{k} = c{i}; else, parts{k} = sprintf('%.17g', c(i)); end
    end
    fprintf(fid, '%s\n', strjoin(parts, ','));
  end
  fclose(fid);
end
