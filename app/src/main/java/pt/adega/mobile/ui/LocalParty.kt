package pt.adega.mobile.ui

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.*
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import pt.adega.mobile.domain.LanAddress
import java.net.*
import java.util.concurrent.TimeUnit

/** Resolve only the transport address. TLS still verifies the public hostname. */
internal class PartyTransport(address: String) {
    private val client = OkHttpClient.Builder().proxy(Proxy.NO_PROXY)
        .dns(object : Dns {
            override fun lookup(hostname: String): List<InetAddress> {
                val ip = LanAddress.parse(address)
                if (hostname != "adega-connect.duckdns.org" || ip == null || ip[0].toInt()==127)
                    throw UnknownHostException()
                return listOf(InetAddress.getByAddress(ip))
            }
        }).retryOnConnectionFailure(false).followRedirects(false)
        .callTimeout(5, TimeUnit.SECONDS).build()

    fun request(op: String, data: JSONObject, auth: String?): JSONObject {
        val req = Request.Builder().url("https://adega-connect.duckdns.org:9445/api/party/$op")
            .header("Origin","https://adega-connect.duckdns.org:9445")
        if (op!="catalog") req.post(data.toString().toRequestBody("application/json".toMediaType()))
        if (auth!=null) req.header("Authorization",auth)
        return client.newCall(req.build()).execute().use {
            if (it.code==403) throw SecurityException()
            if (it.code==404) error("inactive")
            val result=JSONObject(requireNotNull(it.body).string())
            if (!it.isSuccessful) throw IllegalArgumentException(result.optString("message","Pedido recusado."))
            result
        }
    }
}

private fun JSONObject.strings(key:String): List<String> {
    val a=optJSONArray(key) ?: return emptyList()
    return List(a.length()){a.getString(it)}
}

@Composable
internal fun LocalParty(model:AdegaViewModel, address:String, initial:String, owner:String?) {
    val transport=remember(address) { PartyTransport(address) }
    PartyPanel(initial,owner,{model.foreground && (owner==null || owner==model.partyOwner())},transport::request)
}

@Composable
internal fun PartyPanel(initial:String,owner:String?,active:()->Boolean,
                        request:(String,JSONObject,String?)->JSONObject) {
    val allowed by rememberUpdatedState(active)
    val transport by rememberUpdatedState(request)
    val scope=rememberCoroutineScope()
    var ticket by remember { mutableStateOf<String?>(null) }
    var seat by remember { mutableStateOf<JSONObject?>(null) }
    var connected by remember { mutableStateOf(false) }
    var catalog by remember { mutableStateOf<JSONObject?>(null) }
    var state by remember { mutableStateOf<JSONObject?>(null) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("A ligar ao Acer…") }
    var denied by remember { mutableStateOf(false) }
    var pin by remember { mutableStateOf(initial) }
    var name by remember { mutableStateOf("") }

    suspend fun send(op:String, body:JSONObject=JSONObject()) {
        if (busy && (op=="state" || body.optString("command")=="state")) return
        while (busy) delay(25)
        if (denied || !allowed()) return
        busy=true
        try {
            val auth=when(op){
                "host" -> "Bearer $owner"
                "answer","state" -> ticket?.let{"Party $it"}
                else -> null
            }
            val selected = transport
            val res=withContext(Dispatchers.IO){selected(op,body,auth)}
            if (op=="join" && !res.has("token") || op!="catalog" && op!="join" && !res.has("phase")) {
                message="Resposta do jogo inválida."
                return
            }
            connected=true
            when(op){
                "catalog" -> catalog=res
                "join" -> {
                    ticket=res.getString("token")
                    seat=res.getJSONObject("state")
                    if(owner==null) state=seat
                }
                "state","answer" -> { seat=res; if(owner==null) state=res }
                "host" -> {
                    state=res
                    if(res.optString("room") != seat?.optString("room")) {ticket=null;seat=null}
                }
                else -> state=res
            }
            if (message.startsWith("A ligar") || message.startsWith("Certificado") || message.startsWith("Ativa") || message.startsWith("Sem ligação") || body.optString("command")!="state" && op!="state") message=""
        } catch(e:CancellationException){throw e}
        catch(e:SecurityException){
            if(owner==null || op=="host") state=null
            seat=null;ticket=null;denied=op=="host"
            message=if(denied) "Sessão sem autorização. Volta a iniciar sessão." else "A sala fechou. Entra novamente."
        } catch(e:javax.net.ssl.SSLException){connected=false;message="Certificado público inválido. Confirma a data e o servidor."}
        catch(e:IllegalArgumentException){message=e.message ?: "Pedido inválido."}
        catch(e:Exception){connected=false;message=if(e.message=="inactive") "Ativa o After Hours no Acer." else "Sem ligação ao jogo. Confirma o Wi-Fi e a porta 9445."}
        finally {busy=false}
    }
    LaunchedEffect(Unit){
        while(isActive && !denied){
            if (!allowed()) { delay(500);continue }
            when {
                catalog==null -> send("catalog")
                owner!=null -> {
                    send("host",JSONObject().put("command","state"))
                    if(ticket!=null && connected && state?.optInt("step")!=seat?.optInt("step")) send("state")
                }
                ticket!=null -> send("state")
            }
            delay(if(message.isNotEmpty()) 2400L else 900L)
        }
    }
    val s=state
    val c=catalog
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()),verticalArrangement=Arrangement.spacedBy(10.dp)){
        Text(if(owner!=null)"Anfitrião" else "Jogador", style=MaterialTheme.typography.titleLarge)
        if(connected && !denied) Text("Acer ligado · rede local",style=MaterialTheme.typography.labelMedium)
        if(message.isNotBlank()) Text(message)
        if(c==null || denied) return@Column
        if(s==null && owner==null){
            OutlinedTextField(pin,{pin=it.filter(Char::isDigit).take(6)},label={Text("PIN")})
            OutlinedTextField(name,{name=it.take(18)},label={Text("Alcunha")})
            val avatar=selector("Mascote",c.strings("avatars"))
            Primary("Entrar",!busy && pin.length==6 && name.isNotBlank()){
                scope.launch{send("join",JSONObject().put("pin",pin).put("name",name).put("avatar",avatar))}
            }
            return@Column
        }
        if(s==null){Text("A verificar a sala…");return@Column}
        val phase=s.getString("phase")
        val games=c.getJSONObject("games")
        fun act(cmd:String, data:JSONObject=JSONObject()){
            data.put("command",cmd).put("room",s.opt("room")).put("step",s.opt("step")).put("proposal",s.opt("proposal"))
            scope.launch{send("host",data)}
        }
        if (phase=="lobby" && owner==null){
            val roster=s.getJSONArray("players")
            Text(List(roster.length()){roster.getJSONObject(it).getString("name")}.joinToString(" · "))
        }
        if(s.has("proposal")){
            val d=s.getJSONObject("proposalData")
            val action=mapOf("next" to "Avançar","close" to "Fechar sala","accept" to "Atribuir pontos","skip" to "Saltar","pause" to "Pausa","resume" to "Retomar","replay" to "Revanche")
            Text("Pedido da televisão")
            Text(action[d.getString("command")] ?: listOf(games.optString(d.optString("game")),d.optInt("rounds").toString()+" rondas",d.optString("category"),d.optString("difficulty"),if(d.optBoolean("teams"))"Equipas" else "Individual").joinToString(" · "))
            Primary("Confirmar",true){act("approve")}
            TextButton({act("reject")}){Text("Recusar")}
        } else if(phase=="idle"){
            Text("Criar sala",style=MaterialTheme.typography.titleLarge)
            var group by remember { mutableStateOf("") }
            OutlinedTextField(group,{group=it.take(36)},singleLine=true,label={Text("Nome da sessão · opcional")})
            val ids=games.keys().asSequence().toList().sortedBy { it!="quiz" }
            val game=ids[selector("Jogo",ids.map{games.getString(it)})]
            val rounds=listOf("5","1","3","8","12","20","30")
            val n=rounds[selector("Rondas",rounds)]
            val category=listOf("Todas")+c.strings("categories")
            val cat=category[selector("Categoria",category)]
            val levels=listOf("Todas","Fácil","Médio","Difícil")
            val diff=levels[selector("Dificuldade",levels)]
            val team=selector("Modo",listOf("Individual","Equipas"))
            val seconds=listOf(0,15,30,45,60)[selector("Respostas",listOf("Tempo original","15 s","30 s","45 s","60 s"))]
            Primary("Abrir sala",true){act("create",JSONObject().put("group",group.trim().ifEmpty{"Amigos"}).put("seconds",seconds).put("game",game).put("rounds",n.toInt()).put("teams",team==1).put("category",cat).put("difficulty",diff))}
        } else {
            Text(s.optString("title")+" · "+s.getJSONArray("players").length()+" à mesa")
            if(s.has("pin")) {
                Text(s.optString("group")+" · PIN "+s.getString("pin"),style=MaterialTheme.typography.titleLarge)
                RoomQr(s.getString("pin"))
            }
            if(phase=="paused") Text("Partida em pausa")
            if(s.optDouble("end",0.0)>0) Text(kotlin.math.ceil(s.getDouble("end")-s.getDouble("now")).toInt().toString()+" s")
            for(k in listOf("actor","prompt")) if(s.has(k)) Text(s.getString(k))
            s.strings("roles").forEach{Text(it)}
            s.optJSONObject("result")?.let{Text(it.optString("title"));Text(it.optString("note"))}
            s.optJSONArray("ranking")?.let{a->repeat(a.length()){val p=a.getJSONObject(it);Text(p.getString("name")+" · "+p.getInt("score")+" pts")}}
            if(owner!=null){
                if(phase=="lobby"){
                    if(ticket==null){
                        var join by remember { mutableStateOf(false) }
                        TextButton({join=!join}){Text("Jogar também")}
                        if(join){
                            OutlinedTextField(name,{name=it.take(18)},singleLine=true,label={Text("Alcunha")})
                            val avatar=selector("Mascote",c.strings("avatars"))
                            Primary("Sentar-me à mesa", name.isNotBlank()){
                                scope.launch { send("join",JSONObject().put("pin",s.getString("pin")).put("name",name).put("avatar",avatar)) }
                            }
                        }
                    } else Text("Também estás a jogar.")
                    val roster=s.getJSONArray("players")
                    var selected by remember(s.optString("room"),s.optInt("step")){mutableIntStateOf(-1)}
                    repeat(roster.length()){index->
                        val player=roster.getJSONObject(index)
                        val nick=player.getString("name")
                        if(selected==index){
                            TextButton({act("remove",JSONObject().put("index",index).put("name",nick));selected=-1}){Text("Confirmar saída de "+nick)}
                            TextButton({selected=-1}){Text("Cancelar")}
                        } else TextButton({selected=index}){Text(player.getString("avatar")+" "+nick+" · Retirar")}
                    }
                }
                if(phase=="podium") Primary("Revanche",true){act("replay")}
                if(phase=="paused") Primary("Retomar",true){act("resume")}
                if(s.optDouble("end",0.0)>0) TextButton({act("pause")}){Text("Pausa")}
                if(phase=="judge") Primary("Conseguiram",true){act("accept")}
                if(phase !in listOf("paused","podium")) Primary(if(phase=="lobby")"Começar" else "Avançar",true){act("next")}
                if(phase !in listOf("lobby","result","podium","paused")) TextButton({act("skip")}){Text("Saltar")}
                var confirmClose by remember { mutableStateOf(false) }
                if (confirmClose) {
                    Primary("Sim, terminar para todos",true){act("close")}
                    TextButton({confirmClose=false}){Text("Continuar a jogar")}
                } else TextButton({confirmClose=true}){Text("Fechar sala")}
            }
            val player=if(owner==null) s else seat
            if(player!=null && player.optInt("step")==s.optInt("step") && phase !in listOf("lobby","result","podium","paused")) key(s.getInt("step")){
                val s=player
                if(owner!=null) Text("A tua vez",style=MaterialTheme.typography.titleLarge)
                if(s.has("secret")){
                    var reveal by remember {mutableStateOf(false)}
                    LaunchedEffect(reveal,allowed()){if(allowed())delay(3000);reveal=false}
                    TextButton({reveal=true}){Text(if(reveal)s.getString("secret") else "Ver em privado")}
                }
                if(s.optBoolean("submitted")) Text("Resposta recebida.")
                else if(s.optBoolean("canAnswer")){
                    fun answer(v:Any){scope.launch{send("answer",JSONObject().put("room",s.getString("room")).put("step",s.getInt("step")).put("value",v))}}
                    val opts=s.strings("options")
                    when {
                        phase=="write" || s.optString("kind")=="estimate" -> {
                            var v by remember{mutableStateOf("")}
                            OutlinedTextField(v,{v=it.take(90)})
                            Primary("Enviar",v.isNotBlank()){if(phase=="write")answer(v) else v.toIntOrNull()?.let{answer(it)}}
                        }
                        s.optString("kind")=="order" -> {
                            val order=remember{mutableStateListOf<Int>()}
                            opts.forEachIndexed{i,o->TextButton({order.add(i)},enabled=i !in order){Text(o+" "+(order.indexOf(i)+1))}}
                            TextButton({order.clear()}){Text("Recomeçar")}
                            Primary("Confirmar",order.size==opts.size){answer(org.json.JSONArray(order))}
                        }
                        else -> opts.forEachIndexed{i,o->if(i.toString() !in s.strings("excluded")) Primary(o,true){answer(i)}}
                    }
                    TextButton({answer("Passo")}){Text("Prefiro passar")}
                } else Text("Acompanha a televisão.")
            }
        }
    }
}

@Composable
private fun selector(title:String,labels:List<String>):Int {
    var index by remember{mutableIntStateOf(0)}
    var open by remember{mutableStateOf(false)}
    Box {
        OutlinedButton({open=true}){Text("$title · "+labels[index])}
        DropdownMenu(open,{open=false}){
            labels.forEachIndexed{i,label->DropdownMenuItem(text={Text(label)},onClick={index=i;open=false})}
        }
    }
    return index
}


@Composable
private fun RoomQr(pin:String) {
    val bitmap=remember(pin){
        val bits=QRCodeWriter().encode(PARTY+"#"+pin,BarcodeFormat.QR_CODE,360,360)
        val pixels=IntArray(360*360){if(bits[it%360,it/360]) 0xff1c1410.toInt() else -1}
        android.graphics.Bitmap.createBitmap(pixels,360,360,android.graphics.Bitmap.Config.ARGB_8888).asImageBitmap()
    }
    Image(bitmap,"QR da sala",Modifier.size(176.dp))
}
