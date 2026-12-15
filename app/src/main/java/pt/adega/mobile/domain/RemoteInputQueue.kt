package pt.adega.mobile.domain

import kotlin.math.roundToInt
import java.util.ArrayDeque

sealed interface RemoteInput {
    data class Move(val x: Double, val y: Double): RemoteInput
    data class Scroll(val steps: Int): RemoteInput
    data class Click(val button: String): RemoteInput
    data class Text(val text: String): RemoteInput
    data class Key(val key: String): RemoteInput
}

/** Main-thread FIFO. Coalesce only adjacent motion; never merge distinct clicks. */
class RemoteInputQueue(private val capacity: Int = 48) {
    private val items = ArrayDeque<RemoteInput>()
    init { require(capacity > 0) }
    val pending get() = items.isNotEmpty()
    val motionFirst get() = items.peekFirst() is RemoteInput.Move || items.peekFirst() is RemoteInput.Scroll
    fun move(x: Double, y: Double) {
        if (!x.isFinite() || !y.isFinite()) return
        val old = items.lastOrNull() as? RemoteInput.Move
        if (old != null) items.removeLast()
        if (items.size < capacity) items.addLast(RemoteInput.Move((x + (old?.x ?: 0.0)).coerceIn(-200.0,200.0), (y + (old?.y ?: 0.0)).coerceIn(-200.0,200.0)))
    }
    fun scroll(steps: Int) {
        if (steps == 0) return
        val old = items.lastOrNull() as? RemoteInput.Scroll
        if (old != null) items.removeLast()
        val total = (steps.toLong() + (old?.steps ?: 0)).coerceIn(-10,10).toInt()
        if (total != 0 && items.size < capacity) items.addLast(RemoteInput.Scroll(total))
    }
    fun enqueue(batch: List<RemoteInput>): Boolean {
        if (batch.size > capacity - items.size) return false
        items.addAll(batch)
        return true
    }
    fun take(): RemoteInput? {
        while (items.isNotEmpty()) {
            val item = items.removeFirst()
            if (item is RemoteInput.Move) {
                val x = item.x.roundToInt(); val y = item.y.roundToInt()
                if (x == 0 && y == 0) continue
                return RemoteInput.Move(x.toDouble(), y.toDouble())
            }
            return item
        }
        return null
    }
    // Preserve logical edit boundaries in the FIFO. Combine only adjacent unsent text on the wire.
    fun takeForWire(): RemoteInput? {
        val first = take()
        if (first !is RemoteInput.Text) return first
        val text = StringBuilder(first.text)
        while (true) {
            val next = items.peekFirst() as? RemoteInput.Text ?: break
            if (text.length + next.text.length > 256) break
            text.append(next.text)
            items.removeFirst()
        }
        return RemoteInput.Text(text.toString())
    }

    fun clear() = items.clear()
}

/** The editor mirrors only text typed since opening it, not the remote document.
 * Both composing and confirmed text use suffix replacement. The remote cursor must remain at the end of the mirrored text. */
fun keyboardDelta(old: String, next: String): List<RemoteInput>? {
    if (next.length > 256 || next.any { Character.isISOControl(it) || Character.isSurrogate(it) || Character.getType(it) in setOf(Character.UNASSIGNED.toInt(), Character.FORMAT.toInt(), Character.PRIVATE_USE.toInt(), Character.LINE_SEPARATOR.toInt(), Character.PARAGRAPH_SEPARATOR.toInt()) || (Character.isSpaceChar(it) && it != ' ') }) return null
    var common = 0
    while (common < minOf(old.length, next.length) && old[common] == next[common]) common++
    val result = ArrayList<RemoteInput>()
    repeat(old.length - common) { result.add(RemoteInput.Key("BackSpace")) }
    if (common < next.length) result.add(RemoteInput.Text(next.substring(common)))
    return result
}


/** Tracks the text accepted by the local FIFO, including provisional IME text.
 * It is not a remote acknowledgement or a copy of the active X11 document. */
class LiveKeyboardSync {
    var text: String = ""
        private set

    fun replace(next: String, enqueue: (List<RemoteInput>) -> Boolean): Boolean {
        val batch = keyboardDelta(text, next) ?: return false
        if (batch.isNotEmpty() && !enqueue(batch)) return false
        text = next
        return true
    }

    /** Enqueue any final edit and Return as one ordered batch; never send Return first. */
    fun enter(next: String, enqueue: (List<RemoteInput>) -> Boolean): Boolean {
        val batch = keyboardDelta(text, next) ?: return false
        if (!enqueue(batch + RemoteInput.Key("Return"))) return false
        text = ""
        return true
    }

    fun backspace(enqueue: (List<RemoteInput>) -> Boolean): Boolean =
        if (text.isEmpty()) enqueue(listOf(RemoteInput.Key("BackSpace")))
        else replace(text.dropLast(1), enqueue)
}
