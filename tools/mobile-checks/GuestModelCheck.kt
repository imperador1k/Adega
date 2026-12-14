import pt.adega.mobile.domain.*
fun main() {
    val states = listOf("OWNER","ADMIN","GUEST")
    var count = 0
    for ((i, role) in states.withIndex()) {
        for ((j, other) in states.withIndex()) {
            val m = MobileState(identity=Identity(role,role), control=ControlState(Controller(other,1L,100L),false,10))
            check(m.canAcquire == (i<j)); count++
            check(!m.copy(busy=true).canAcquire); count++
        }
        val free = MobileState(identity=Identity(role,role),control=ControlState(null,false,10))
        check(free.canAcquire); count++
        val own = free.copy(control=ControlState(Controller(role,1L,100L),true,10))
        check(own.canTrackPointer && own.canSend && !own.canAcquire); count++
    }
    println("$count guest priority model checks passed")
}
