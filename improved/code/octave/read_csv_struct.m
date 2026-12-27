function T = read_csv_struct(file)
% Read a comma-separated file with a header line into a struct of text columns (cellstr).
% Quoted fields (with commas inside) are read as one field.
  if exist(file, 'file') ~= 2
    error('read_csv_struct: input missing: %s', file);
  end
  fid = fopen(file, 'r');
  hdr = strtrim(fgetl(fid));
  names = strsplit(hdr, ',');
  fmt = repmat('%q', 1, numel(names));
  C = textscan(fid, fmt, 'Delimiter', ',', 'ReturnOnError', false);
  fclose(fid);
  T = struct();
  for k = 1:numel(names)
    T.(strtrim(names{k})) = strtrim(C{k});
  end
end
