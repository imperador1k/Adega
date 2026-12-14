import pt.adega.mobile.domain.*

fun main() {
    var count = 0
    fun verify(value: Boolean) { check(value); count++ }
    val queue = RemoteInputQueue()
    val sync = LiveKeyboardSync()
    fun drain(): List<RemoteInput> = buildList { while (queue.pending) queue.take()?.let { add(it) } }
    // Typical IME: successive provisional strings, then same committed string.
    verify(sync.replace("a", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Text("a")))
    verify(sync.replace("ad", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Text("d")))
    verify(sync.replace("adega", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Text("ega")))
    verify(sync.replace("adega", queue::enqueue))
    verify(drain().isEmpty())
    // IME candidate rewrite and deletion while the dialog remains open.
    verify(sync.replace("Adega", queue::enqueue))
    verify(drain() == List(5) { RemoteInput.Key("BackSpace") } + RemoteInput.Text("Adega"))
    verify(sync.backspace(queue::enqueue))
    verify(drain() == listOf(RemoteInput.Key("BackSpace")))
    verify(sync.text == "Adeg")
    // Final text and Enter must be atomic, even if the IME is still composing.
    verify(sync.enter("Adega", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Text("a"), RemoteInput.Key("Return")))
    verify(sync.text.isEmpty())
    verify(sync.enter("", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Key("Return")))
    verify(sync.backspace(queue::enqueue))
    verify(drain() == listOf(RemoteInput.Key("BackSpace")))
    verify(sync.replace("olá", queue::enqueue))
    verify(sync.replace("olá 123", queue::enqueue))
    verify(sync.enter("olá 123", queue::enqueue))
    verify(drain() == listOf(RemoteInput.Text("olá"), RemoteInput.Text(" 123"), RemoteInput.Key("Return")))
    val small = RemoteInputQueue(1)
    verify(!sync.enter("x", small::enqueue))
    verify(sync.text.isEmpty() && !small.pending)
    verify(sync.replace("x", small::enqueue))
    verify(!sync.replace("xy", small::enqueue))
    verify(sync.text == "x")
    verify(!sync.enter("x", small::enqueue))
    verify(sync.text == "x")
    verify(small.take() == RemoteInput.Text("x"))
    verify(sync.enter("x", small::enqueue))
    verify(small.take() == RemoteInput.Key("Return"))
    verify(!sync.replace("x\ny", queue::enqueue))
    verify(sync.text.isEmpty() && !queue.pending)
    println("$count live keyboard synchronization checks passed")
}
