package es.azulones.jarvismobile

import android.content.Context
import android.graphics.*
import android.os.SystemClock
import android.view.View
import kotlin.math.*

/** Original procedural instrument: no image assets, no microphone access. */
class ReactorView(context: Context) : View(context) {
    var state = "EN ESPERA"
        set(value) { field = value; invalidate() }
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val cyan = Color.rgb(101, 228, 246)
    private val muted = Color.rgb(38, 101, 126)

    override fun onWindowFocusChanged(hasWindowFocus: Boolean) {
        super.onWindowFocusChanged(hasWindowFocus)
        if (hasWindowFocus) invalidate()
    }
    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val t = (SystemClock.uptimeMillis() % 60000) / 1000f
        val cx = width / 2f
        val cy = height / 2f
        val r = min(width, height) * .43f
        if (r <= 0) return
        val accent = if (state == "PENSANDO" || state == "CARGANDO") Color.rgb(255, 190, 100) else cyan
        fun arc(radius: Float, start: Float, sweep: Float, stroke: Float, color: Int) {
            paint.shader = null; paint.style = Paint.Style.STROKE
            paint.strokeWidth = stroke; paint.color = color
            canvas.drawArc(RectF(cx-radius, cy-radius, cx+radius, cy+radius), start, sweep, false, paint)
        }
        paint.style = Paint.Style.FILL
        paint.shader = RadialGradient(cx, cy, r*1.1f, intArrayOf(0x7538d4ed, 0x221f9bca, 0x0007121e),
            floatArrayOf(0f, .52f, 1f), Shader.TileMode.CLAMP)
        canvas.drawCircle(cx, cy, r*1.1f, paint)
        for (i in 0 until 72) {
            val a = i * Math.PI / 36
            val inner = r * if (i % 6 == 0) .85f else .91f
            paint.shader = null; paint.color = if (i % 6 == 0) cyan else muted
            paint.strokeWidth = if (i % 6 == 0) 2f else 1f
            canvas.drawLine(cx+inner*cos(a).toFloat(), cy+inner*sin(a).toFloat(),
                cx+r*cos(a).toFloat(), cy+r*sin(a).toFloat(), paint)
        }
        arc(r*.98f, 0f, 360f, 1f, muted)
        arc(r*.79f, 0f, 360f, 2f, muted)
        for (i in 0 until 6) {
            val angle = i*60f+t*10
            arc(r*.75f, angle, 43f, r*.08f, Color.rgb(17, 74, 99))
            arc(r*.75f, angle+3, 37f, r*.032f, cyan)
            arc(r*.60f, -angle, 39f, r*.018f, accent)
        }
        val glow = if (state == "PENSANDO" || state == "HABLANDO") .09f else .035f
        val core = r*(.28f+glow*sin(t*4))
        paint.style = Paint.Style.FILL
        paint.shader = RadialGradient(cx, cy, core, intArrayOf(Color.WHITE, cyan, 0x0044ccff),
            floatArrayOf(0f,.4f,1f), Shader.TileMode.CLAMP)
        canvas.drawCircle(cx, cy, core, paint)
        arc(r*.40f, 0f, 360f, 1.5f, accent)
        arc(r*.35f, t*28, 118f, 3f, accent)
        if (state != "EN ESPERA" && isShown && windowVisibility == VISIBLE && hasWindowFocus()) {
            postInvalidateDelayed(66L)
        }
    }
}
