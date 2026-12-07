import c4d

GENERATOR_CODE = '''import c4d
import random
import math

def get_child(index):
    child = op.GetDown()
    for _ in range(index):
        child = child.GetNext() if child else None
    return child

def main():
    seed      = op[c4d.ID_USERDATA, 1]
    count     = max(2, op[c4d.ID_USERDATA, 2])
    diameter  = op[c4d.ID_USERDATA, 3]
    closed    = op[c4d.ID_USERDATA, 4]
    zone      = op[c4d.ID_USERDATA, 5]
    use_start = op[c4d.ID_USERDATA, 6]
    use_end   = op[c4d.ID_USERDATA, 7]

    radius = diameter * 0.5
    rng = random.Random(seed)  # générateur isolé : même seed = même résultat

    pts = []
    for _ in range(count):
        if zone == 0:
            # Disque, distribution uniforme
            a = rng.uniform(0, 2 * math.pi)
            r = radius * math.sqrt(rng.random())
            pts.append(c4d.Vector(math.cos(a) * r, 0, math.sin(a) * r))
        else:
            # Sphère, distribution uniforme dans le volume
            v = c4d.Vector(rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))
            if v.GetLength() == 0:
                v = c4d.Vector(1, 0, 0)
            v.Normalize()
            pts.append(v * (radius * rng.random() ** (1.0 / 3.0)))

    # Points imposés : 1er enfant = début, 2e enfant = fin
    if use_start:
        start = get_child(0)
        if start:
            pts[0] = start.GetMl().off
    if use_end:
        end = get_child(1)
        if end:
            pts[-1] = end.GetMl().off

    spline = c4d.SplineObject(count, c4d.SPLINETYPE_AKIMA)
    spline.SetAllPoints(pts)
    spline[c4d.SPLINEOBJECT_CLOSED] = closed
    spline.Message(c4d.MSG_UPDATE)
    return spline
'''


def add_user_data(obj, dtype, name, default, customgui=None, **kwargs):
    bc = c4d.GetCustomDataTypeDefault(dtype)
    bc[c4d.DESC_NAME] = name
    bc[c4d.DESC_SHORT_NAME] = name
    bc[c4d.DESC_DEFAULT] = default
    if customgui is not None:
        bc[c4d.DESC_CUSTOMGUI] = customgui
    for key, value in kwargs.items():
        bc[getattr(c4d, key)] = value
    descid = obj.AddUserData(bc)
    obj[descid] = default
    return descid


def make_null(name, pos, parent):
    null = c4d.BaseObject(c4d.Onull)
    null.SetName(name)
    null[c4d.NULLOBJECT_DISPLAY] = c4d.NULLOBJECT_DISPLAY_SPHERE
    null[c4d.NULLOBJECT_RADIUS] = 10.0
    null.SetRelPos(pos)
    null.InsertUnder(parent)
    doc.AddUndo(c4d.UNDOTYPE_NEW, null)
    return null


def main():
    doc.StartUndo()

    obj = c4d.BaseObject(c4d.Opython)
    obj.SetName("Spline aléatoire (seed)")
    obj[c4d.OPYTHON_CODE] = GENERATOR_CODE

    # 1 : Seed
    add_user_data(obj, c4d.DTYPE_LONG, "Seed", 1234,
                  c4d.CUSTOMGUI_LONG)

    # 2 : Points (total)
    add_user_data(obj, c4d.DTYPE_LONG, "Points", 10,
                  c4d.CUSTOMGUI_LONG, DESC_MIN=2)

    # 3 : Diamètre
    add_user_data(obj, c4d.DTYPE_REAL, "Diamètre", 400.0,
                  c4d.CUSTOMGUI_REAL, DESC_UNIT=c4d.DESC_UNIT_METER)

    # 4 : Fermée
    add_user_data(obj, c4d.DTYPE_BOOL, "Fermée", False,
                  c4d.CUSTOMGUI_BOOL)

    # 5 : Zone (cycle)
    cycle = c4d.BaseContainer()
    cycle.SetString(0, "Disque (plan XZ)")
    cycle.SetString(1, "Sphère (volume)")
    bc = c4d.GetCustomDataTypeDefault(c4d.DTYPE_LONG)
    bc[c4d.DESC_NAME] = "Zone"
    bc[c4d.DESC_SHORT_NAME] = "Zone"
    bc[c4d.DESC_CUSTOMGUI] = c4d.CUSTOMGUI_CYCLE
    bc[c4d.DESC_CYCLE] = cycle
    bc[c4d.DESC_DEFAULT] = 0
    descid = obj.AddUserData(bc)
    obj[descid] = 0

    # 6 : Début (1er enfant)
    add_user_data(obj, c4d.DTYPE_BOOL, "Début (1er enfant)", True,
                  c4d.CUSTOMGUI_BOOL)

    # 7 : Fin (2e enfant)
    add_user_data(obj, c4d.DTYPE_BOOL, "Fin (2e enfant)", True,
                  c4d.CUSTOMGUI_BOOL)

    doc.InsertObject(obj)
    doc.AddUndo(c4d.UNDOTYPE_NEW, obj)

    # Nulls enfants : ordre important (début puis fin)
    make_null("Début", c4d.Vector(-200, 0, 0), obj)
    make_null("Fin", c4d.Vector(200, 0, 0), obj)

    doc.SetActiveObject(obj, c4d.SELECTION_NEW)

    doc.EndUndo()
    c4d.EventAdd()


if __name__ == '__main__':
    main()

