import pt.adega.mobile.domain.*
fun main() {
    val a = ScrollAccumulator()
    check(a.add(-12.0) == 0)
    check(a.add(-12.0) == -1)
    check(a.add(48.0) == 2)
    check(a.add(10000.0) == 10)
    check(a.add(Double.NaN) == 0)
    a.add(20.0); a.clear(); check(a.add(4.0) == 0)
    val b = PointerBuffer()
    b.scroll(-3); b.scroll(-2); check(b.take() == PointerCommand.Scroll(-5))
    b.scroll(100); check(b.take() == PointerCommand.Scroll(10))
    b.scroll(3); b.scroll(-3); check(!b.pending)
    b.move(3.0, 4.0); b.scroll(2); check(b.take() == PointerCommand.Move(3, 4)); check(b.take() == PointerCommand.Scroll(2))
    b.tap(); b.scroll(2); check(b.take() == PointerCommand.Tap && !b.pending)
    b.scroll(-2); b.tap(); b.move(10.0, 10.0); check(b.take() == PointerCommand.Scroll(-2) && !b.pending)
    b.scroll(3); b.clear(); check(!b.pending && b.take() == null)
    println("14 scroll checks passed")
}
