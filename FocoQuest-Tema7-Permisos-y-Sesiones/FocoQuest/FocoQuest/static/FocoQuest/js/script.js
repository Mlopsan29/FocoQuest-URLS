// Botón "Subir": aparece al bajar la página y vuelve al principio al pulsarlo
document.addEventListener("DOMContentLoaded", function () {
    var boton = document.getElementById("btn-subir");
    if (!boton) {
        return;
    }
    window.addEventListener("scroll", function () {
        if (window.scrollY > 200) {
            boton.style.display = "block";
        } else {
            boton.style.display = "none";
        }
    });
    boton.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
});

// Registro: muestra solo el objetivo que corresponde al tipo de usuario elegido (estudiante o trabajador).
document.addEventListener("DOMContentLoaded", function () {
    var rol = document.getElementById("id_rol");
    var campoEstudiante = document.getElementById("campo-objetivo_estudiante");
    var campoTrabajador = document.getElementById("campo-objetivo_trabajador");
    if (!rol || !campoEstudiante || !campoTrabajador) {
        return;
    }
    function actualizar() {
        campoEstudiante.style.display = (rol.value === "2") ? "flex" : "none";
        campoTrabajador.style.display = (rol.value === "3") ? "flex" : "none";
    }
    rol.addEventListener("change", actualizar);
    actualizar();
});
