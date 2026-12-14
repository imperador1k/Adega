import pt.adega.mobile.domain.PilotProtocol as P
fun main() {
    check(P.healthMatches("ok", "0.6-dev", "linux-pilot", "identity-control-linux-pilot"))
    check(!P.healthMatches("ok", "0.6-dev", "simulation", "identity-control-preview"))
    check(!P.healthMatches("ok", "0.4-dev", "linux-pilot", "identity-control-linux-pilot"))
    check(!P.healthMatches("ok", "0.6-dev", "linux-pilot", "wrong"))
    check(P.actionMatches("accepted","linux-pilot","pointer.move","pointer.move",1,1,true,"dispatched"))
    check(P.actionMatches("accepted","linux-pilot","app.launch","app.launch",1,1,false,"launched"))
    check(P.actionMatches("accepted","linux-pilot","app.home","app.home",1,1,false,"launched"))
    check(P.actionMatches("accepted","linux-pilot","app.home","app.home",1,1,true,"dispatched"))
    check(!P.actionMatches("accepted","simulation","pointer.move","pointer.move",1,1,false,""))
    check(!P.actionMatches("accepted","linux-pilot","pointer.move","pointer.move",1,2,true,"dispatched"))
    check(!P.actionMatches("accepted","linux-pilot","pointer.move","pointer.click",1,1,true,"dispatched"))
    check(!P.actionMatches("accepted","linux-pilot","pointer.move","pointer.move",1,1,false,"dispatched"))
    check(!P.actionMatches("accepted","linux-pilot","pointer.move","pointer.move",1,1,false,"launched"))
    check(!P.actionMatches("accepted","linux-pilot","app.launch","app.launch",1,1,true,"dispatched"))
    println("14 pilot protocol checks passed")
}
