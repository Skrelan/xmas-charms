"""Depth-buffered close views of the cadkit scene for relief inspection."""

import sys
from pathlib import Path

import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

from cadkit.geometry import parts


def shoot(folder, view, eye, scale=56, size=960):
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.045, 0.065, 0.12)
    renderer.SetBackground2(0.18, 0.24, 0.32)
    renderer.GradientBackgroundOn()
    renderer.SetUseSSAO(True)
    renderer.SetSSAORadius(4)
    renderer.SetSSAOBias(0.06)
    renderer.SetSSAOKernelSize(96)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(0)
    win.SetSize(size, size)
    win.AddRenderer(renderer)
    for i, (p, a) in enumerate(parts(folder / "assembly.json")):
        if view == "exploded":
            a.apply_translation([0, [44, -22, 0, -44, 22, 0][i], -22 if i == 5 else 0])
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(a.vertices, deep=True))
        faces = vtk.vtkCellArray()
        faces.SetCells(
            len(a.faces),
            numpy_to_vtkIdTypeArray(
                np.column_stack([np.full(len(a.faces), 3), a.faces]).ravel(), deep=True
            ),
        )
        data = vtk.vtkPolyData()
        data.SetPoints(pts)
        data.SetPolys(faces)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(data)
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        prop = actor.GetProperty()
        prop.SetColor(*(np.array(list(bytes.fromhex(p.color[1:]))) / 255))
        prop.SetAmbient(0.18)
        prop.SetDiffuse(0.82)
        prop.SetSpecular(0.32 if i == 0 else 0.12)
        prop.SetSpecularPower(22)
        renderer.AddActor(actor)
    camera = renderer.GetActiveCamera()
    target = np.array([0, 0, 38 if view == "exploded" else 49])
    camera.SetPosition(*(target + np.array(eye) * 250))
    camera.SetFocalPoint(*target)
    camera.SetViewUp(0, 1, 0) if view == "top" else camera.SetViewUp(0, 0, 1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()
    lights = vtk.vtkLightKit()
    lights.SetKeyLightIntensity(0.85)
    lights.SetKeyLightAzimuth(-40)
    lights.AddLightsToRenderer(renderer)
    win.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(win)
    capture.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetInputConnection(capture.GetOutputPort())
    out = folder / "previews"
    out.mkdir(exist_ok=True)
    writer.SetFileName(str(out / (view + ".png")))
    writer.Write()
    win.Finalize()


if __name__ == "__main__":
    views = dict(
        front=(0, -1, 0),
        assembled=(0.32, -1, 0.16),
        rear=(0, 1, 0),
        side=(1, 0, 0),
        top=(0, 0, 1),
        isometric=(1, -1, 0.82),
        exploded=(1, -0.48, 0.44),
    )
    for v in sys.argv[2:] or views:
        shoot(
            Path(sys.argv[1]), v, views[v], {"exploded": 85, "top": 42, "isometric": 63}.get(v, 55)
        )
