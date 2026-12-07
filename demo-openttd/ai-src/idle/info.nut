class Idle extends AIInfo {
  function GetAuthor() { return "x"; }
  function GetName() { return "idle"; }
  function GetShortName() { return "IDLE"; }
  function GetDescription() { return "x"; }
  function GetVersion() { return 1; }
  function GetDate() { return "2026-01-01"; }
  function CreateInstance() { return "Idle"; }
  function GetAPIVersion() { return "15"; }
}
RegisterAI(Idle());
