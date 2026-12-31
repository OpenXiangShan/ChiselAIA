package aia

import chisel3._
import chisel3.experimental.dataview._
import freechips.rocketchip.amba.axi4._
import scala.collection.immutable.SeqMap

class VerilogAXI4Record(val params: AXI4BundleParameters) extends Record {
  override val elements: SeqMap[String, Data] = SeqMap.from(
    VerilogAXI4Record.flatten(new AXI4Bundle(params)).map { case (name, field) =>
      val request = name.startsWith("aw") || name.startsWith("ar") || name.startsWith("w")
      val output = request != name.endsWith("ready")
      name -> (if (output) Output(field.cloneType) else Input(field.cloneType))
    }
  )
}

object VerilogAXI4Record {
  private def flatten(data: Data, prefix: String = ""): Seq[(String, Data)] = data match {
    case record: Record => record.elements.toSeq.flatMap { case (name, field) =>
      flatten(field, prefix + (if (name == "bits") "" else name))
    }
    case vector: Vec[_] => vector.zipWithIndex.flatMap { case (field, index) =>
      flatten(field, s"${prefix}_${index}")
    }.toSeq
    case _ => Seq(prefix -> data)
  }

  implicit val axi4View: DataView[VerilogAXI4Record, AXI4Bundle] = DataView.mapping(
    record => new AXI4Bundle(record.params),
    (record, bundle) => flatten(bundle).map { case (name, field) => record.elements(name) -> field }
  )
}
