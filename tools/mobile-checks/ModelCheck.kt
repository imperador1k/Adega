import pt.adega.mobile.domain.*
fun main() {
    val owner = Identity("OWNER", "Owner")
    val admin = Identity("ADMIN", "Admin")
    val ownerLease = Controller("OWNER", 1, 100)
    val adminLease = Controller("ADMIN", 2, 100)
    check(!MobileState().canSend)
    check(!MobileState(identity=owner).canAcquire)
    check(MobileState(identity=owner, control=ControlState(null,false,10)).canAcquire)
    check(MobileState(identity=owner, control=ControlState(adminLease,false,10)).canAcquire)
    check(!MobileState(identity=admin, control=ControlState(ownerLease,false,10)).canAcquire)
    check(MobileState(identity=owner, control=ControlState(ownerLease,true,10)).canSend)
    check(!MobileState(identity=owner, control=ControlState(ownerLease,true,10),busy=true).canSend)
    check(!MobileState(identity=owner, control=ControlState(adminLease,false,10)).canSend)
    check(entertainmentApps.map {it.id}.toSet().size==8)
    println("9 model checks passed")
}
