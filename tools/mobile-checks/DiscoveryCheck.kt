import pt.adega.mobile.domain.DiscoveryCandidate
fun main() {
    val type = DiscoveryCandidate.TYPE
    check(DiscoveryCandidate.address(type,9443,"1","10.70.29.213") == "10.70.29.213")
    check(DiscoveryCandidate.address("_adega._tcp",9443,"1","192.168.1.88") == "192.168.1.88")
    for (ip in listOf(null,"127.0.0.1","8.8.8.8","10.01.0.2","10.0.0.256"," 10.1.2.3","::1","adega.home.arpa")) {
        check(DiscoveryCandidate.address(type,9443,"1",ip) == null)
    }
    check(DiscoveryCandidate.address("_http._tcp.",9443,"1","10.1.2.3") == null)
    check(DiscoveryCandidate.address(type,9444,"1","10.1.2.3") == null)
    check(DiscoveryCandidate.address(type,9443,"2","10.1.2.3") == null)
    check(DiscoveryCandidate.address(type,9443,null,"10.1.2.3") == null)
    println("14 discovery candidate checks passed")
}
