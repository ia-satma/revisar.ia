# 🚀 BATERÍA DE PROMPTS - REVISAR.IA A PRODUCCIÓN

## INSTRUCCIONES DE USO
Ejecuta cada prompt en orden. Cada uno es autónomo y construye sobre el anterior.
Copia y pega cada prompt completo en tu asistente de IA.

---

# ═══════════════════════════════════════════════════════════════
# FASE 1: PERSISTENCIA DE DATOS (CRÍTICO - ~12h)
# ═══════════════════════════════════════════════════════════════

## PROMPT 1.1: Conectar ChatbotArchivo → PostgreSQL
```
CONTEXTO: Tengo un chatbot de onboarding en `archivo_chat_service.py` y `ChatbotArchivo.jsx` que recolecta datos de empresas en 8 pasos pero NO los persiste. Los datos se pierden al cerrar.

ARCHIVOS RELEVANTES:
- backend/services/archivo_chat_service.py (servicio del chatbot)
- frontend/src/components/ChatbotArchivo.jsx (UI del chat)
- backend/services/empresa_service.py (CRUD de empresas)
- backend/models/empresa.py o donde esté el modelo Company

TAREA:
1. Analiza el flujo actual del chatbot y qué datos recolecta en cada paso
2. Crea un endpoint POST /api/onboarding/complete que:
   - Reciba todos los datos recolectados del chat
   - Valide los campos obligatorios (nombre empresa, RFC, giro, contacto)
   - Cree la empresa en PostgreSQL tabla `companies`
   - Asocie el usuario actual a esa empresa en `allowed_companies`
   - Retorne el ID de la empresa creada
3. Modifica ChatbotArchivo.jsx para que al completar el paso 8:
   - Llame al endpoint con todos los datos acumulados
   - Muestre confirmación de empresa creada
   - Redirija al dashboard con la empresa activa
4. Agrega manejo de errores y rollback si falla

ENTREGABLES:
- Código del endpoint completo
- Modificaciones al frontend
- Test de integración del flujo
```

---

## PROMPT 1.2: Migrar Proyectos de Demo Mode a MongoDB Real
```
CONTEXTO: En `database.py` los proyectos usan `demo_projects` en memoria. Sin MONGO_URL configurado, todo se pierde al reiniciar.

ARCHIVOS RELEVANTES:
- backend/database.py (contiene demo_projects dict)
- backend/services/proyecto_service.py (si existe)
- backend/models/proyecto.py (modelo de proyecto)

TAREA:
1. Revisa database.py y encuentra todas las referencias a `demo_projects`
2. Crea/modifica la conexión a MongoDB con fallback:
   ```python
   # Si MONGO_URL existe, usar MongoDB real
   # Si no, loggear WARNING pero NO usar demo mode en producción
   ```
3. Implementa el repositorio de proyectos con MongoDB:
   - create_project(project_data, empresa_id) -> project_id
   - get_project(project_id) -> Project
   - get_projects_by_empresa(empresa_id) -> List[Project]
   - update_project(project_id, updates) -> Project
   - delete_project(project_id) -> bool
4. Migra TODAS las funciones que usan demo_projects al nuevo repositorio
5. Agrega índices en MongoDB para `empresa_id` y `created_at`

IMPORTANTE:
- Cada proyecto DEBE tener `empresa_id` como campo obligatorio
- Agregar `created_by` (user_id) para auditoría
- Timestamps: created_at, updated_at

ENTREGABLES:
- mongodb_client.py con conexión robusta
- proyecto_repository.py con todas las operaciones
- Migración de database.py sin demo_projects
```

---

## PROMPT 1.3: Persistir Estado de Deliberación
```
CONTEXTO: El deliberation_orchestrator.py (1,689 líneas) maneja el workflow E1→E5 pero el estado de deliberación también puede perderse.

ARCHIVOS RELEVANTES:
- backend/services/deliberation_orchestrator.py
- backend/models/deliberation.py (si existe)

TAREA:
1. Crea modelo DeliberationState en MongoDB:
   ```python
   {
     "_id": ObjectId,
     "project_id": str,
     "empresa_id": str,
     "current_stage": "E1" | "E2" | "E3" | "E4" | "E5",
     "stage_results": {
       "E1": { "agent_outputs": [...], "completed_at": datetime },
       "E2": { ... }
     },
     "status": "in_progress" | "completed" | "paused" | "failed",
     "created_at": datetime,
     "updated_at": datetime
   }
   ```
2. Modifica el orchestrator para:
   - Guardar estado después de cada etapa completada
   - Poder resumir deliberación desde cualquier punto
   - Recuperar estado al reconectar (para SSE)
3. Endpoint GET /api/deliberation/{project_id}/state para consultar progreso
4. Endpoint POST /api/deliberation/{project_id}/resume para continuar

ENTREGABLES:
- Modelo y repositorio de DeliberationState
- Orchestrator modificado con persistencia
- Tests de resume desde cada etapa
```

---

## PROMPT 1.4: Persistir Sesiones de Chat del Archivo
```
CONTEXTO: Las conversaciones del ChatbotArchivo se pierden. Necesitamos historial.

TAREA:
1. Crea tabla/colección `chat_sessions`:
   ```sql
   CREATE TABLE chat_sessions (
     id UUID PRIMARY KEY,
     user_id UUID REFERENCES users(id),
     empresa_id UUID REFERENCES companies(id) NULL,
     session_type VARCHAR(50), -- 'onboarding', 'consulta', 'soporte'
     messages JSONB, -- Array de {role, content, timestamp}
     metadata JSONB, -- Datos extraídos del onboarding
     status VARCHAR(20), -- 'active', 'completed', 'abandoned'
     created_at TIMESTAMP,
     completed_at TIMESTAMP
   );
   ```
2. Modifica archivo_chat_service.py:
   - Crear sesión al iniciar chat
   - Guardar cada mensaje intercambiado
   - Actualizar metadata conforme se extraen datos
   - Marcar como completed al finalizar onboarding
3. Endpoint GET /api/chat/history para ver sesiones anteriores

ENTREGABLES:
- Migración SQL para chat_sessions
- Servicio actualizado con persistencia
- UI para ver historial (opcional)
```

---

# ═══════════════════════════════════════════════════════════════
# FASE 2: MULTI-TENANCY REAL (CRÍTICO - ~9h)
# ═══════════════════════════════════════════════════════════════

## PROMPT 2.1: Middleware de Tenant Context
```
CONTEXTO: El sistema NO aísla datos por empresa. Un usuario puede ver proyectos de cualquier empresa.

ARCHIVOS RELEVANTES:
- backend/auth.py (autenticación JWT)
- backend/main.py o app.py (donde se registran middlewares)
- Todos los routers/endpoints

TAREA:
1. Crea middleware `TenantContextMiddleware`:
   ```python
   class TenantContext:
       empresa_id: str | None = None
       user_id: str
       allowed_companies: List[str]

   # Almacenar en contexto de request (contextvars)
   tenant_context: ContextVar[TenantContext] = ContextVar('tenant')
   ```

2. El middleware debe:
   - Extraer user_id del JWT
   - Cargar allowed_companies del usuario
   - Si header X-Empresa-ID presente, validar que está en allowed_companies
   - Setear TenantContext para toda la request
   - Rechazar con 403 si empresa no autorizada

3. Crea decorador `@require_empresa` para endpoints que necesitan contexto:
   ```python
   @router.get("/proyectos")
   @require_empresa
   async def get_proyectos():
       ctx = get_tenant_context()
       return proyecto_service.get_by_empresa(ctx.empresa_id)
   ```

4. Crea helper `get_current_empresa_id()` para usar en servicios

ENTREGABLES:
- tenant_middleware.py completo
- Decoradores y helpers
- Documentación de uso
```

---

## PROMPT 2.2: Filtrar Proyectos por Empresa
```
CONTEXTO: Los queries de proyectos no filtran por empresa_id.

ARCHIVOS RELEVANTES:
- backend/services/proyecto_service.py
- backend/database.py
- Todos los endpoints de /api/proyectos

TAREA:
1. AUDITA todos los métodos que leen proyectos:
   - get_all_projects() → DEBE requerir empresa_id
   - get_project(id) → DEBE validar que pertenece a la empresa
   - search_projects() → DEBE filtrar por empresa

2. Modifica CADA query para incluir filtro:
   ```python
   # ANTES (INSEGURO)
   def get_projects():
       return db.projects.find({})

   # DESPUÉS (SEGURO)
   def get_projects(empresa_id: str):
       return db.projects.find({"empresa_id": empresa_id})
   ```

3. Agrega validación en updates/deletes:
   ```python
   def delete_project(project_id: str, empresa_id: str):
       result = db.projects.delete_one({
           "_id": project_id,
           "empresa_id": empresa_id  # ← CRÍTICO
       })
       if result.deleted_count == 0:
           raise NotFoundError("Proyecto no encontrado o no autorizado")
   ```

4. Actualiza TODOS los endpoints para usar el tenant context

ENTREGABLES:
- Lista de todos los métodos modificados
- Tests que verifiquen aislamiento (user A no ve proyectos de empresa B)
```

---

## PROMPT 2.3: Aislar Deliberaciones y Defense Files
```
CONTEXTO: Las deliberaciones y expedientes también deben estar aislados por empresa.

ARCHIVOS RELEVANTES:
- backend/services/deliberation_orchestrator.py
- backend/services/defense_file_generator.py
- backend/services/pcloud_service.py

TAREA:
1. Agrega empresa_id a TODAS las deliberaciones:
   - Al crear deliberación, heredar empresa_id del proyecto
   - Validar en cada operación de lectura

2. Defense Files por empresa:
   - Carpeta en pCloud: `/revisar_ia/{empresa_id}/defense_files/`
   - Metadata del archivo debe incluir empresa_id
   - Listar solo archivos de la empresa actual

3. Agrega empresa_id a:
   - Entradas de bitácora (versioning)
   - Notificaciones por email
   - Cualquier otro recurso compartido

4. Crea índices compuestos:
   ```javascript
   db.deliberations.createIndex({ "empresa_id": 1, "created_at": -1 })
   db.defense_files.createIndex({ "empresa_id": 1, "project_id": 1 })
   ```

ENTREGABLES:
- Todos los servicios actualizados
- Migraciones para datos existentes (agregar empresa_id)
- Tests de aislamiento
```

---

## PROMPT 2.4: Tests de Seguridad Multi-Tenant
```
CONTEXTO: Necesitamos garantizar que el aislamiento funciona.

TAREA:
1. Crea suite de tests `test_multitenancy.py`:

```python
class TestMultiTenantIsolation:
    """
    Escenario: 2 empresas (A y B), 2 usuarios (user_a en A, user_b en B)
    """

    def test_user_cannot_see_other_company_projects(self):
        # user_a crea proyecto en empresa A
        # user_b intenta listar → no debe ver el proyecto

    def test_user_cannot_access_other_company_project_by_id(self):
        # user_a crea proyecto
        # user_b intenta GET /proyectos/{id} → 404 o 403

    def test_user_cannot_delete_other_company_project(self):
        # user_a crea proyecto
        # user_b intenta DELETE → debe fallar

    def test_user_cannot_access_other_company_deliberation(self):
        # Similar para deliberaciones

    def test_user_cannot_download_other_company_defense_file(self):
        # Similar para defense files

    def test_user_with_multiple_companies_can_switch(self):
        # user_c tiene acceso a A y B
        # Puede ver proyectos de ambas al cambiar X-Empresa-ID
```

2. Agrega estos tests al CI/CD como BLOQUEANTES

ENTREGABLES:
- test_multitenancy.py completo
- Configuración de CI para ejecutarlos
```

---

# ═══════════════════════════════════════════════════════════════
# FASE 3: TEMPLATES RAG DESCARGABLES (VALOR - ~15h)
# ═══════════════════════════════════════════════════════════════

## PROMPT 3.1: Crear Estructura de Templates
```
CONTEXTO: Los 42 templates están definidos en agents_config.py pero NO existen como archivos. El usuario no puede descargar ni personalizar nada.

ARCHIVOS RELEVANTES:
- backend/config/agents_config.py (donde están definidos los 42 templates)

TAREA:
1. Crea la estructura de carpetas:
   ```
   templates/
   ├── A1_EGIA/
   │   ├── carta_compromiso_direccion.docx
   │   ├── politica_cumplimiento.docx
   │   └── ...
   ├── A2_PMO/
   │   ├── plan_proyecto_sat.docx
   │   ├── cronograma_master.xlsx
   │   └── ...
   ├── A3_FISCAL/
   │   ├── dictamen_fiscal.docx
   │   ├── calculo_diferencias.xlsx
   │   └── ...
   ... (para cada agente)
   ```

2. Para CADA template en agents_config.py, crea el archivo real con:
   - Estructura profesional del documento
   - Placeholders con formato {{NOMBRE_CAMPO}}:
     - {{EMPRESA_NOMBRE}}
     - {{EMPRESA_RFC}}
     - {{FECHA_ACTUAL}}
     - {{PROYECTO_NOMBRE}}
     - {{MONTO_CREDITO}}
     - etc.
   - Instrucciones de llenado en comentarios

3. Crea manifest.json en cada carpeta de agente:
   ```json
   {
     "agent_id": "A3_FISCAL",
     "agent_name": "Agente Fiscal",
     "templates": [
       {
         "id": "dictamen_fiscal",
         "name": "Dictamen Fiscal",
         "filename": "dictamen_fiscal.docx",
         "description": "Documento para presentar ante el SAT",
         "required_fields": ["EMPRESA_RFC", "PERIODO_FISCAL", "MONTO"],
         "category": "obligatorio"
       }
     ]
   }
   ```

ENTREGABLES:
- Todos los 42 archivos de template creados
- manifest.json para cada agente
- Script de validación que verifica que todos existen
```

---

## PROMPT 3.2: API de Templates
```
CONTEXTO: Necesitamos endpoints para listar y descargar templates.

TAREA:
1. Crea `template_service.py`:
   ```python
   class TemplateService:
       def list_templates_by_agent(agent_id: str) -> List[TemplateInfo]
       def get_template_info(agent_id: str, template_id: str) -> TemplateInfo
       def get_template_file(agent_id: str, template_id: str) -> bytes
       def get_all_templates() -> Dict[str, List[TemplateInfo]]
   ```

2. Crea endpoints en `template_routes.py`:
   ```python
   @router.get("/templates")
   async def list_all_templates():
       """Lista todos los templates agrupados por agente"""

   @router.get("/templates/{agent_id}")
   async def list_agent_templates(agent_id: str):
       """Lista templates de un agente específico"""

   @router.get("/templates/{agent_id}/{template_id}/download")
   async def download_template(agent_id: str, template_id: str):
       """Descarga el archivo template original"""
       return FileResponse(...)

   @router.get("/templates/{agent_id}/{template_id}/info")
   async def get_template_info(agent_id: str, template_id: str):
       """Metadata del template incluyendo campos requeridos"""
   ```

3. Agrega caché para manifest.json (se lee una vez al inicio)

ENTREGABLES:
- template_service.py
- template_routes.py
- Tests de endpoints
```

---

## PROMPT 3.3: Motor de Personalización de Templates
```
CONTEXTO: Los templates tienen placeholders {{CAMPO}} que deben reemplazarse con datos reales.

TAREA:
1. Crea `template_engine.py`:
   ```python
   class TemplateEngine:
       def fill_template(
           template_path: str,
           data: Dict[str, Any],
           output_format: str = "docx"  # o "pdf"
       ) -> bytes:
           """
           1. Carga el template .docx
           2. Reemplaza todos los {{CAMPO}} con valores de data
           3. Opcionalmente convierte a PDF
           4. Retorna el documento generado
           """

       def validate_data(
           template_id: str,
           data: Dict[str, Any]
       ) -> List[str]:
           """Retorna lista de campos faltantes"""

       def get_required_fields(template_id: str) -> List[FieldInfo]:
           """Lista campos con tipo y descripción"""
   ```

2. Usa python-docx para manipular .docx:
   ```python
   from docx import Document

   def replace_placeholders(doc_path: str, data: dict) -> Document:
       doc = Document(doc_path)
       for paragraph in doc.paragraphs:
           for key, value in data.items():
               placeholder = f"{{{{{key}}}}}"
               if placeholder in paragraph.text:
                   paragraph.text = paragraph.text.replace(placeholder, str(value))
       # También reemplazar en tablas, headers, footers
       return doc
   ```

3. Endpoint para generar documento personalizado:
   ```python
   @router.post("/templates/{agent_id}/{template_id}/generate")
   async def generate_document(
       agent_id: str,
       template_id: str,
       data: Dict[str, Any],
       format: str = "docx"
   ):
       # Validar campos requeridos
       missing = template_engine.validate_data(template_id, data)
       if missing:
           raise HTTPException(400, f"Campos faltantes: {missing}")

       # Generar documento
       doc_bytes = template_engine.fill_template(
           f"templates/{agent_id}/{template_id}.docx",
           data,
           format
       )

       return StreamingResponse(
           io.BytesIO(doc_bytes),
           media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
           headers={"Content-Disposition": f"attachment; filename={template_id}_filled.docx"}
       )
   ```

ENTREGABLES:
- template_engine.py con reemplazo robusto
- Soporte para tablas y estilos
- Conversión a PDF (usando libreoffice o similar)
- Tests con casos de borde (campos vacíos, caracteres especiales)
```

---

## PROMPT 3.4: UI de Templates en Frontend
```
CONTEXTO: El usuario necesita una interfaz para ver, descargar y personalizar templates.

ARCHIVOS RELEVANTES:
- frontend/src/components/ (componentes existentes)
- frontend/src/pages/ (páginas)

TAREA:
1. Crea página `TemplatesPage.jsx`:
   - Vista de todos los templates agrupados por agente
   - Filtros: por agente, por categoría, búsqueda
   - Cards con: nombre, descripción, botón descargar

2. Crea componente `TemplateCard.jsx`:
   ```jsx
   <TemplateCard
     template={template}
     onDownload={() => downloadTemplate(template.id)}
     onCustomize={() => openCustomizeModal(template)}
   />
   ```

3. Crea modal `TemplateCustomizeModal.jsx`:
   - Formulario dinámico basado en required_fields
   - Preview del documento (iframe con PDF)
   - Botones: "Descargar Original", "Generar Personalizado"

4. Crea componente `TemplateFieldForm.jsx`:
   - Renderiza campos según tipo (text, date, number, select)
   - Validación en tiempo real
   - Autocompletado con datos de la empresa actual

5. Integra en sidebar/navegación:
   - Sección "Documentos" o "Templates"
   - Badge con cantidad de templates disponibles

ENTREGABLES:
- Todos los componentes React
- Integración con API de templates
- Estilos consistentes con el diseño actual
```

---

## PROMPT 3.5: Templates Pre-llenados desde Deliberación
```
CONTEXTO: Después de una deliberación, los templates deberían pre-llenarse con datos del proyecto.

TAREA:
1. Al completar deliberación, identificar templates relevantes:
   ```python
   def get_recommended_templates(deliberation_result) -> List[str]:
       templates = []
       if deliberation_result.has_fiscal_issues:
           templates.extend(["dictamen_fiscal", "calculo_diferencias"])
       if deliberation_result.requires_defense:
           templates.extend(["escrito_defensa", "recurso_revocacion"])
       return templates
   ```

2. Mapear datos del proyecto a campos de template:
   ```python
   def map_project_to_template_data(project, deliberation) -> Dict:
       return {
           "EMPRESA_NOMBRE": project.empresa.nombre,
           "EMPRESA_RFC": project.empresa.rfc,
           "FECHA_ACTUAL": datetime.now().strftime("%d/%m/%Y"),
           "MONTO_CREDITO": deliberation.monto_determinado,
           "PERIODO_FISCAL": deliberation.periodo,
           "FUNDAMENTOS_LEGALES": deliberation.stage_results["E4"]["fundamentos"],
           # ... más campos
       }
   ```

3. En UI de resultados de deliberación:
   - Sección "Documentos Recomendados"
   - Botón "Generar con datos del proyecto"
   - Preview antes de descargar

ENTREGABLES:
- Lógica de recomendación de templates
- Mapeo automático de datos
- Integración en flujo de deliberación
```

---

# ═══════════════════════════════════════════════════════════════
# BONUS: SCRIPTS DE MIGRACIÓN Y VERIFICACIÓN
# ═══════════════════════════════════════════════════════════════

## PROMPT BONUS 1: Script de Verificación de Producción
```
TAREA: Crea script `verify_production_readiness.py`:

```python
"""
Ejecutar antes de deploy: python verify_production_readiness.py
"""

checks = []

# 1. Verificar conexiones
def check_postgres():
    try:
        # Conectar y hacer query simple
        return True, "PostgreSQL OK"
    except:
        return False, "PostgreSQL FAILED"

def check_mongodb():
    try:
        # Conectar y hacer query simple
        return True, "MongoDB OK"
    except:
        return False, "MongoDB FAILED - proyectos no persistirán"

# 2. Verificar configuración
def check_env_vars():
    required = ["DATABASE_URL", "MONGO_URL", "JWT_SECRET", "ANTHROPIC_API_KEY"]
    missing = [v for v in required if not os.getenv(v)]
    if missing:
        return False, f"Variables faltantes: {missing}"
    return True, "Variables OK"

# 3. Verificar templates
def check_templates():
    manifest_files = glob("templates/*/manifest.json")
    if len(manifest_files) < 10:
        return False, f"Solo {len(manifest_files)} agentes con templates"

    # Verificar que cada template en manifest existe
    for manifest in manifest_files:
        ...
    return True, f"{len(manifest_files)} agentes con templates OK"

# 4. Verificar multi-tenancy
def check_multitenancy():
    # Verificar que todos los endpoints de proyectos requieren empresa_id
    ...

# 5. Generar reporte
def generate_report():
    results = [
        check_postgres(),
        check_mongodb(),
        check_env_vars(),
        check_templates(),
        check_multitenancy(),
    ]

    print("=" * 50)
    print("VERIFICACIÓN DE PRODUCCIÓN")
    print("=" * 50)

    all_ok = True
    for ok, msg in results:
        status = "✅" if ok else "❌"
        print(f"{status} {msg}")
        if not ok:
            all_ok = False

    print("=" * 50)
    if all_ok:
        print("🚀 LISTO PARA PRODUCCIÓN")
    else:
        print("🔴 NO LISTO - Corregir errores arriba")

    return all_ok
```

ENTREGABLES:
- Script completo ejecutable
- Integración con CI/CD (fail si no pasa)
```

---

## PROMPT BONUS 2: Migración de Datos Existentes
```
TAREA: Crea script de migración para datos existentes:

```python
"""
migrate_to_multitenancy.py

Ejecutar UNA VEZ para agregar empresa_id a datos existentes.
"""

async def migrate():
    # 1. Crear empresa "Default" para datos huérfanos
    default_empresa = await create_empresa({
        "nombre": "Empresa Migración",
        "rfc": "XAXX010101000",
        "status": "migration"
    })

    # 2. Asignar todos los proyectos sin empresa_id
    result = await db.projects.update_many(
        {"empresa_id": {"$exists": False}},
        {"$set": {"empresa_id": default_empresa.id}}
    )
    print(f"Migrados {result.modified_count} proyectos")

    # 3. Asignar deliberaciones
    result = await db.deliberations.update_many(
        {"empresa_id": {"$exists": False}},
        {"$set": {"empresa_id": default_empresa.id}}
    )
    print(f"Migradas {result.modified_count} deliberaciones")

    # 4. Asignar usuarios admin a empresa default
    await db.users.update_many(
        {"role": "admin", "allowed_companies": {"$size": 0}},
        {"$push": {"allowed_companies": default_empresa.id}}
    )

    # 5. Crear índices
    await db.projects.create_index([("empresa_id", 1), ("created_at", -1)])
    await db.deliberations.create_index([("empresa_id", 1)])

    print("✅ Migración completada")
```

ENTREGABLES:
- Script de migración idempotente (puede correrse múltiples veces)
- Backup automático antes de migrar
- Reporte de cambios
```

---

# RESUMEN DE EJECUCIÓN

| Fase | Prompts | Tiempo Est. | Prioridad |
|------|---------|-------------|-----------|
| 1. Persistencia | 1.1 - 1.4 | 12h | 🔴 CRÍTICO |
| 2. Multi-Tenancy | 2.1 - 2.4 | 9h | 🔴 CRÍTICO |
| 3. Templates RAG | 3.1 - 3.5 | 15h | 🟡 VALOR |
| Bonus | B1, B2 | 3h | ⚪ Útil |

**Total estimado: ~39 horas de desarrollo**

## Orden Recomendado de Ejecución:
1. PROMPT 1.2 (MongoDB) - Base para todo
2. PROMPT 2.1 (Middleware tenant) - Seguridad
3. PROMPT 2.2 (Filtrar proyectos) - Aislamiento
4. PROMPT 1.1 (Chatbot → DB) - Onboarding funcional
5. PROMPT 1.3 (Deliberación persist) - Workflow robusto
6. PROMPT 3.1 (Crear templates) - Valor de producto
7. Resto en cualquier orden

---
*Generado para revisar.ia - Enero 2025*
