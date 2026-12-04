// La Cueva de Petra — comportamiento mínimo de la interfaz (sin dependencias).
(function () {
  "use strict";

  // Menú móvil
  var barra = document.querySelector(".barra");
  var boton = document.querySelector(".barra__boton");
  if (barra && boton) {
    boton.addEventListener("click", function () {
      var abierta = barra.getAttribute("data-abierta") === "true";
      barra.setAttribute("data-abierta", String(!abierta));
      boton.setAttribute("aria-expanded", String(!abierta));
    });
  }

  // Cerrar avisos
  document.querySelectorAll(".aviso button").forEach(function (b) {
    b.addEventListener("click", function () { b.closest(".aviso").remove(); });
  });

  // Vista previa de la imagen que se va a subir
  var archivo = document.getElementById("imagen_archivo");
  var vista = document.getElementById("vista-previa");
  if (archivo && vista) {
    archivo.addEventListener("change", function () {
      var f = archivo.files && archivo.files[0];
      if (!f || !f.type.startsWith("image/")) return;
      var url = URL.createObjectURL(f);
      vista.innerHTML = "";
      var img = document.createElement("img");
      img.src = url;
      img.alt = "Vista previa de la imagen seleccionada";
      img.onload = function () { URL.revokeObjectURL(url); };
      vista.appendChild(img);
    });
  }

  // Formularios POST: confirmación (si la piden) y un solo envío.
  // Evita que un doble clic en "Apartar" cree dos folios o descuente dos piezas.
  document.querySelectorAll('form[method="post"]').forEach(function (form) {
    form.addEventListener("submit", function (e) {
      var pregunta = form.getAttribute("data-confirmar");
      if (pregunta && !window.confirm(pregunta)) { e.preventDefault(); return; }
      if (form.dataset.enviando === "1") { e.preventDefault(); return; }
      form.dataset.enviando = "1";
      var boton = e.submitter || form.querySelector("button[type=submit], button:not([type])");
      if (boton) {
        boton.setAttribute("aria-busy", "true");
        boton.setAttribute("aria-disabled", "true");
        boton.dataset.textoOriginal = boton.textContent;
      }
    });
  });
  // Si el usuario regresa con el botón "Atrás", reactivar formularios.
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-enviando]").forEach(function (f) {
      delete f.dataset.enviando;
      f.querySelectorAll("[aria-busy]").forEach(function (b) { b.removeAttribute("aria-busy"); b.removeAttribute("aria-disabled"); });
    });
  });

  // Formulario de producto: avisar si se sale con cambios sin guardar.
  var editable = document.querySelector("form[data-avisar-cambios]");
  if (editable) {
    var sucio = false;
    editable.addEventListener("input", function () { sucio = true; });
    editable.addEventListener("submit", function () { sucio = false; });
    window.addEventListener("beforeunload", function (e) { if (sucio) { e.preventDefault(); e.returnValue = ""; } });
  }

  // Al cargar un formulario con errores, llevar el foco al primer campo inválido.
  var invalido = document.querySelector('[aria-invalid="true"]');
  if (invalido) { invalido.focus(); }

  // Cerrar el panel de "Cancelar folio" al hacer clic fuera
  document.addEventListener("click", function (e) {
    document.querySelectorAll("details.cancelar[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute("open");
    });
  });
})();
