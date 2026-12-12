package com.bburmazhy

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.pdf.PdfRenderer
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import java.io.File
import java.io.FileOutputStream
import kotlin.math.abs
import kotlin.math.min

class MainActivity:ComponentActivity(){ override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);setContent{MaterialTheme{Screen()}}} }

@Composable fun Screen(){
 val ctx= LocalContext.current
 val chars= remember{(0xA000..0xA48C).map{String(Character.toChars(it))}}
 var query by remember{mutableStateOf("")}; var selected by remember{mutableStateOf(chars.first())}
 var brush by remember{mutableStateOf("钢笔")}; var strokes by remember{mutableStateOf(listOf<List<Offset>>())}
 var active by remember{mutableStateOf(listOf<Offset>())}; var source by remember{mutableStateOf<Bitmap?>(null)}
 var a by remember{mutableStateOf<Offset?>(null)}; var b by remember{mutableStateOf<Offset?>(null)}
 var info by remember{mutableStateOf("选择字符后绘画，或导入图片/PDF。")}
 fun save(bitmap:Bitmap,kind:String){val dir=File(ctx.filesDir,"bburmazhy/samples/U+%04X".format(selected.codePointAt(0)));dir.mkdirs();val f=File(dir,"${kind}_${System.currentTimeMillis()}.png");FileOutputStream(f).use{bitmap.compress(Bitmap.CompressFormat.PNG,100,it)};info="已保存 ${f.name}"}
 val imagePicker=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()){uri->if(uri!=null)try{ctx.contentResolver.openInputStream(uri)?.use{source=BitmapFactory.decodeStream(it)};info="图片已载入"}catch(e:Exception){info=e.message?: "图片读取失败"}}
 val pdfPicker=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()){uri->if(uri!=null)try{val fd=ctx.contentResolver.openFileDescriptor(uri,"r")!!;fd.use{PdfRenderer(it).use{r->r.openPage(0).use{p->val bmp=Bitmap.createBitmap(p.width*2,p.height*2,Bitmap.Config.ARGB_8888);p.render(bmp,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);source=bmp}}};info="PDF 第一页已载入"}catch(e:Exception){info=e.message?: "PDF读取失败"}}
 Column(Modifier.fillMaxSize().padding(8.dp)){
  Text("bburmazhy 1.0.1",style=MaterialTheme.typography.titleLarge)
  Row(Modifier.weight(1f)){
   Column(Modifier.weight(.28f)){
    OutlinedTextField(query,{query=it},label={Text("搜索字符/码位")})
    LazyColumn{items(chars.filter{query.isBlank()||it.contains(query)||"%04x".format(it.codePointAt(0)).contains(query.lowercase())||"u+%04x".format(it.codePointAt(0)).contains(query.lowercase())}){ch->TextButton(onClick={selected=ch;strokes=emptyList();active=emptyList()}){Text(ch,style=MaterialTheme.typography.headlineSmall)}}}
   }
   Column(Modifier.weight(.72f)){
    Row(Modifier.weight(1f)){
     Column(Modifier.weight(1f)){
      Text("绘画：$selected");Row{listOf("钢笔","毛笔","马克笔").forEach{TextButton(onClick={brush=it}){Text(it)}}}
      Canvas(Modifier.fillMaxSize().background(Color.White).pointerInput(brush){detectDragGestures(onDragStart={active=listOf(it)},onDrag={c,_->active=active+c.position},onDragEnd={if(active.isNotEmpty())strokes=strokes+listOf(active);active=emptyList()})}){
       drawLine(Color.LightGray,Offset(size.width/2,0f),Offset(size.width/2,size.height));drawLine(Color.LightGray,Offset(0f,size.height/2),Offset(size.width,size.height/2))
       (strokes+listOf(active)).forEach{pts->if(pts.size>1){val path=Path().apply{moveTo(pts.first().x,pts.first().y);pts.drop(1).forEach{lineTo(it.x,it.y)}};drawPath(path,Color.Black.copy(alpha=if(brush=="马克笔").4f else 1f),style=Stroke(if(brush=="毛笔")12f else if(brush=="马克笔")20f else 5f))}}
      }
     }
     Column(Modifier.weight(1f)){
      Text("PDF / 图片")
      Button(onClick={imagePicker.launch(arrayOf("image/*"))}){Text("导入图片")}
      Button(onClick={pdfPicker.launch(arrayOf("application/pdf"))}){Text("导入 PDF")}
      source?.let{bmp->Canvas(Modifier.fillMaxSize().background(Color.White).pointerInput(bmp){detectDragGestures(onDragStart={a=it;b=it},onDrag={c,_->b=c.position})}){
       drawContext.canvas.nativeCanvas.drawBitmap(bmp,null,RectF(0f,0f,size.width,size.height),Paint(Paint.FILTER_BITMAP_FLAG))
       if(a!=null&&b!=null)drawRect(Color.Red,Offset(min(a!!.x,b!!.x),min(a!!.y,b!!.y)),Size(abs(a!!.x-b!!.x),abs(a!!.y-b!!.y)),style=Stroke(2f))
      }}
     }
    }
    Row{
     Button(onClick={try{val out=Bitmap.createBitmap(900,900,Bitmap.Config.ARGB_8888);val c=android.graphics.Canvas(out);c.drawColor(android.graphics.Color.WHITE);val p=Paint(Paint.ANTI_ALIAS_FLAG).apply{color=android.graphics.Color.BLACK;style=Paint.Style.STROKE;strokeCap=Paint.Cap.ROUND;strokeWidth=if(brush=="毛笔")12f else if(brush=="马克笔")20f else 5f};(strokes+listOf(active)).forEach{pts->if(pts.size>1){val path=android.graphics.Path();path.moveTo(pts.first().x,pts.first().y);pts.drop(1).forEach{path.lineTo(it.x,it.y)};c.drawPath(path,p)}};save(out,"draw")}catch(e:Exception){info=e.message?: "保存失败"}}){Text("保存绘画 PNG")}
     Button(onClick={try{val bmp=source?:error("请先导入图片/PDF");val p=a?:error("请先框选");val q=b?:error("请先框选");val l=(min(p.x,q.x)/900f*bmp.width).toInt().coerceIn(0,bmp.width-1);val t=(min(p.y,q.y)/900f*bmp.height).toInt().coerceIn(0,bmp.height-1);val w=(abs(p.x-q.x)/900f*bmp.width).toInt().coerceAtLeast(1).coerceAtMost(bmp.width-l);val h=(abs(p.y-q.y)/900f*bmp.height).toInt().coerceAtLeast(1).coerceAtMost(bmp.height-t);save(Bitmap.createBitmap(bmp,l,t,w,h),"crop")}catch(e:Exception){info=e.message?: "裁剪失败"}}){Text("保存裁剪")}
     Button(onClick={strokes=emptyList();active=emptyList()}){Text("清空")}
    }
    Text(info)
   }
  }
 }
}
