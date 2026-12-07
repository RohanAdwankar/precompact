// CMDS is prepended by ttd.py: array of [name, args...]; WAIT = ticks to sleep before the final report.
function out(s) { GSLog.Info("OUT " + s); }
function err() { return GSError.GetLastErrorString(); }
function xy(t) { return GSMap.GetTileX(t) + "," + GSMap.GetTileY(t); }
function paxcargo() { foreach (c, _ in GSCargoList()) if (GSCargo.GetCargoLabel(c) == "PASS") return c; }

function towns() {
  local l = GSTownList(); l.Valuate(GSTown.GetPopulation); l.Sort(GSList.SORT_BY_VALUE, false);
  foreach (t, p in l) {
    local a = "none";
    foreach (s, _ in GSStationList(GSStation.STATION_AIRPORT)) if (GSStation.GetNearestTown(s) == t) a = "station" + s;
    out("town " + t + " " + GSTown.GetName(t) + " pop=" + p + " at=" + xy(GSTown.GetLocation(t)) + " airport=" + a);
  }
}
function models() {
  foreach (e, _ in GSEngineList(GSVehicle.VT_AIR)) if (GSEngine.IsBuildable(e))
    out("model " + e + " " + GSEngine.GetName(e) + " cap=" + GSEngine.GetCapacity(e) + " speed=" + GSEngine.GetMaxSpeed(e) + " price=" + GSEngine.GetPrice(e) + " run=" + GSEngine.GetRunningCost(e) + " type=" + GSEngine.GetPlaneType(e));
  foreach (a in [GSAirport.AT_SMALL, GSAirport.AT_LARGE, GSAirport.AT_METROPOLITAN, GSAirport.AT_INTERNATIONAL, GSAirport.AT_COMMUTER, GSAirport.AT_INTERCON])
    if (GSAirport.IsValidAirportType(a)) out("airport_type " + a + " price=" + GSAirport.GetPrice(a));
}
function netWorth() {
  local n = GSCompany.GetBankBalance(GSCompany.COMPANY_FIRST) - GSCompany.GetLoanAmount();
  foreach (v, _ in GSVehicleList()) n += GSVehicle.GetCurrentValue(v);
  foreach (s, _ in GSStationList(GSStation.STATION_AIRPORT)) n += 5000;
  return n;
}
function state() {
  local c = GSCompany.COMPANY_FIRST;
  out("state date=" + GSDate.GetYear(GSDate.GetCurrentDate()) + "-" + GSDate.GetMonth(GSDate.GetCurrentDate()) + "-" + GSDate.GetDayOfMonth(GSDate.GetCurrentDate())
    + " money=" + GSCompany.GetBankBalance(c) + " loan=" + GSCompany.GetLoanAmount() + " maxloan=" + GSCompany.GetMaxLoanAmount()
    + " net=" + netWorth());
  towns(); models();
  foreach (s, _ in GSStationList(GSStation.STATION_AIRPORT)) out("airport " + s + " " + GSStation.GetName(s) + " at=" + xy(GSStation.GetLocation(s)) + " waiting=" + GSStation.GetCargoWaiting(s, paxcargo()) + " rating=" + GSStation.GetCargoRating(s, paxcargo()));
  foreach (v, _ in GSVehicleList()) {
    local o = [];
    for (local i = 0; i < GSOrder.GetOrderCount(v); i++) o.append(GSStation.GetStationID(GSOrder.GetOrderDestination(v, i)));
    try { out("plane " + v + " " + GSEngine.GetName(GSVehicle.GetEngineType(v)) + " route=" + o[0] + "-" + o[1] + " state=" + GSVehicle.GetState(v) + " at=" + xy(GSVehicle.GetLocation(v))
      + " load=" + GSVehicle.GetCargoLoad(v, paxcargo()) + "/" + GSVehicle.GetCapacity(v, paxcargo()) + " reliability=" + GSVehicle.GetReliability(v) + "% value=" + GSVehicle.GetCurrentValue(v)
      + " running_cost=" + GSVehicle.GetRunningCost(v) + " profit_this_year=" + GSVehicle.GetProfitThisYear(v) + " last_year=" + GSVehicle.GetProfitLastYear(v) + " age_days=" + GSVehicle.GetAge(v) + " max_age_days=" + GSVehicle.GetMaxAge(v)); } catch (e) { out("plane " + v + " err " + e); }
  }
}
function find_site(town, type) {
  local w = GSAirport.GetAirportWidth(type), h = GSAirport.GetAirportHeight(type), c = GSTown.GetLocation(town);
  local cx = GSMap.GetTileX(c), cy = GSMap.GetTileY(c);
  for (local r = 0; r <= 14; r++) for (local dx = -r; dx <= r; dx++) for (local dy = -r; dy <= r; dy++) {
    if (abs(dx) != r && abs(dy) != r) continue;
    local t = GSMap.GetTileIndex(cx + dx, cy + dy);
    if (!GSMap.IsValidTile(t) || !GSTile.IsBuildableRectangle(t, w, h)) continue;
    if (GSAirport.BuildAirport(t, type, GSStation.STATION_NEW)) return t;
  }
  return -1;
}
function airport(town, type) {
  if (!GSAirport.IsValidAirportType(type)) { out("error airport type " + type + " not available"); return; }
  local before = GSMoneyBalance();
  local t = find_site(town, type);
  if (t < 0) { out("error no site for airport near town " + town + ": " + err()); return; }
  out("ok airport " + GSStation.GetStationID(t) + " at " + GSTown.GetName(town) + " cost=" + (before - GSMoneyBalance()));
}
function GSMoneyBalance() { return GSCompany.GetBankBalance(GSCompany.COMPANY_FIRST); }
function buy(a, b, e, n) {
  local ta = GSBaseStation.GetLocation(a), tb = GSBaseStation.GetLocation(b);
  local depot = GSAirport.GetHangarOfAirport(ta);
  for (local i = 0; i < n; i++) {
    local before = GSMoneyBalance();
    local v = GSVehicle.BuildVehicle(depot, e);
    if (!GSVehicle.IsValidVehicle(v)) { out("error buy: " + err()); return; }
    GSOrder.AppendOrder(v, ta, GSOrder.OF_FULL_LOAD_ANY); GSOrder.AppendOrder(v, tb, GSOrder.OF_NONE);
    GSVehicle.StartStopVehicle(v);
    out("ok plane " + v + " " + GSEngine.GetName(e) + " " + a + "-" + b + " cost=" + (before - GSMoneyBalance()));
  }
}
function run(cmd) {
  switch (cmd[0]) {
    case "towns": towns(); break;
    case "models": models(); break;
    case "state": state(); break;
    case "airport": airport(cmd[1], cmd.len() > 2 ? cmd[2] : GSAirport.AT_SMALL); break;
    case "buy": buy(cmd[1], cmd[2], cmd[3], cmd[4]); break;
    case "sell": if (GSVehicle.SellVehicle(cmd[1])) out("ok sold " + cmd[1]); else out("error sell: " + err()); break;
    case "loan": if (GSCompany.SetLoanAmount(cmd[1])) out("ok loan " + cmd[1]); else out("error loan: " + err()); break;
    case "advance": break;
  }
}
class TTD extends GSController {
  function Start() {
    while (GSCompany.ResolveCompanyID(GSCompany.COMPANY_FIRST) == GSCompany.COMPANY_INVALID) GSController.Sleep(1);
    local m = GSCompanyMode(GSCompany.COMPANY_FIRST);
    local t0 = GSController.GetTick();
    foreach (cmd in CMDS) run(cmd);
    if (WAIT > 0) { local left = WAIT - (GSController.GetTick() - t0); if (left > 0) GSController.Sleep(left); state(); }
    while (true) GSController.Sleep(1000);
  }
}
