class TTD extends GSInfo {
  function GetAuthor() { return "demo"; }
  function GetName() { return "ttd"; }
  function GetDescription() { return "command runner"; }
  function GetVersion() { return 1; }
  function GetDate() { return "2026-01-01"; }
  function CreateInstance() { return "TTD"; }
  function GetShortName() { return "TTDX"; }
  function GetAPIVersion() { return "15"; }
}
RegisterGS(TTD());
