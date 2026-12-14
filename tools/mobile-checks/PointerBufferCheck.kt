import pt.adega.mobile.domain.*

fun main() {
    val b = PointerBuffer()
    check(!b.pending && b.take() == null)
    b.move(0.5, 0.0); check(!b.pending)
    b.move(0.5, 0.0); check(b.take() == PointerCommand.Move(1, 0))
    b.move(7.0, -9.0); b.move(3.0, 4.0); check(b.take() == PointerCommand.Move(10, -5))
    b.move(9999.0, -9999.0); check(b.take() == PointerCommand.Move(200, -200))
    b.move(Double.NaN, 1.0); check(b.take() == null)
    b.move(5.0, 2.0); b.tap(); check(b.take() == PointerCommand.Move(5, 2))
    b.move(50.0, 50.0); check(b.take() == PointerCommand.Tap); check(!b.pending)
    b.tap(); b.tap(); check(b.take() == PointerCommand.Tap && b.take() == null)
    b.move(10.0, 5.0); b.tap(); b.clear(); check(!b.pending && b.take() == null)
    val state = MobileState(identity = Identity("OWNER", "Owner"), control = ControlState(Controller("OWNER", 1, 100), true, 10), busy = true, pointerSending = true)
    check(state.canTrackPointer && !state.canSend)
    check(!state.copy(control = null).canTrackPointer)
    check(!state.copy(control = ControlState(Controller("ADMIN", 2, 100), false, 10)).canTrackPointer)
    println("13 touchpad/model checks passed")
}
